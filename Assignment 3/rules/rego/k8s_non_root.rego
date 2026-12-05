# METADATA
# title: Kubernetes workloads run as non-root
# description: Every container and init container runs as non-root (runAsNonRoot = true or a non-zero runAsUser) and never with runAsUser = 0.
# custom:
#   id: rego.k8s_non_root
#   tags: [kubernetes, container, root, non-root, runAsNonRoot, runAsUser, securityContext, pod, initContainers, helm]
#   applies_when: "\\broot\\b|non-root|containers?"
#   on_fail: non_compliant
package compliance.k8s_non_root

import rego.v1

workload_kinds := {"Deployment", "StatefulSet", "DaemonSet", "Job", "ReplicaSet", "ReplicationController"}

container_lists := ["containers", "initContainers"]

placeholder := "__helm_template__"

# A value that only Helm fills in (see evidence/iac.py): it cannot be decided from the template alone.
templated(value) if {
	is_string(value)
	contains(value, placeholder)
}

templated(value) if {
	is_object(value)
	object.get(value, placeholder, false) == true
}

# Every manifest of a file: the documents themselves and the objects nested in a List or an OpenShift Template.
manifests contains {"obj": obj, "doc": obj.doc, "path": []} if some obj in input.kubernetes.objects

manifests contains {"obj": obj, "doc": item, "path": ["items", i]} if {
	some obj in input.kubernetes.objects
	obj.kind == "List"
	some i, item in object.get(obj.doc, "items", [])
	is_object(item)
}

manifests contains {"obj": obj, "doc": item, "path": ["objects", i]} if {
	some obj in input.kubernetes.objects
	obj.kind == "Template"
	some i, item in object.get(obj.doc, "objects", [])
	is_object(item)
}

name_of(doc) := object.get(object.get(doc, "metadata", {}), "name", "")

pods contains {
	"m": m, "label": sprintf("%s/%s", [m.doc.kind, name_of(m.doc)]), "spec": m.doc.spec.template.spec,
	"path": array.concat(m.path, ["spec", "template", "spec"]),
} if {
	some m in manifests
	m.doc.kind in workload_kinds
}

pods contains {
	"m": m, "label": sprintf("Pod/%s", [name_of(m.doc)]), "spec": m.doc.spec,
	"path": array.concat(m.path, ["spec"]),
} if {
	some m in manifests
	m.doc.kind == "Pod"
}

pods contains {
	"m": m, "label": sprintf("CronJob/%s", [name_of(m.doc)]), "spec": m.doc.spec.jobTemplate.spec.template.spec,
	"path": array.concat(m.path, ["spec", "jobTemplate", "spec", "template", "spec"]),
} if {
	some m in manifests
	m.doc.kind == "CronJob"
}

# Operator Lifecycle Manager: the deployments of an operator are embedded in its ClusterServiceVersion.
pods contains {
	"m": m, "label": sprintf("ClusterServiceVersion/%s deployment %v", [name_of(m.doc), object.get(d, "name", j)]),
	"spec": d.spec.template.spec,
	"path": array.concat(m.path, ["spec", "install", "spec", "deployments", j, "spec", "template", "spec"]),
} if {
	some m in manifests
	m.doc.kind == "ClusterServiceVersion"
	some j, d in object.get(object.get(object.get(m.doc.spec, "install", {}), "spec", {}), "deployments", [])
}

containers contains {"pod": pod, "container": container, "list": list, "path": array.concat(pod.path, [list, i])} if {
	some pod in pods
	is_object(pod.spec)
	some list in container_lists
	some i, container in object.get(pod.spec, list, [])
	is_object(container)
}

security_context(holder) := sc if {
	sc := object.get(holder, "securityContext", {})
	is_object(sc)
}

security_context(holder) := {} if not is_object(object.get(holder, "securityContext", {}))

# The container-level securityContext wins over the pod-level one.
setting(_, container, key) := value if {
	value := object.get(security_context(container), key, null)
	value != null
}

setting(spec, container, key) := value if {
	object.get(security_context(container), key, null) == null
	value := object.get(security_context(spec), key, null)
	value != null
}

runs_as_root(spec, container) if setting(spec, container, "runAsUser") == 0

non_root(spec, container) if {
	setting(spec, container, "runAsNonRoot") == true
	not runs_as_root(spec, container)
}

# An explicit non-zero UID runs the process as that user, even without the runAsNonRoot guard.
non_root(spec, container) if {
	uid := setting(spec, container, "runAsUser")
	is_number(uid)
	uid > 0
}

undecidable(_, container) if templated(object.get(container, "securityContext", {}))

undecidable(spec, _) if templated(object.get(spec, "securityContext", {}))

undecidable(spec, container) if templated(setting(spec, container, "runAsUser"))

undecidable(spec, container) if templated(setting(spec, container, "runAsNonRoot"))

kind_of("containers") := "container"

kind_of("initContainers") := "init container"

describe(c) := sprintf("%s %s %v", [c.pod.label, kind_of(c.list), object.get(c.container, "name", "?")])

deciding_key(holder) := "runAsNonRoot" if object.get(security_context(holder), "runAsNonRoot", null) != null

deciding_key(holder) := "runAsUser" if {
	object.get(security_context(holder), "runAsNonRoot", null) == null
	object.get(security_context(holder), "runAsUser", null) != null
}

# Cite the setting that decides: the container's own, otherwise the pod's.
pass_path(c) := array.concat(c.path, ["securityContext", deciding_key(c.container)]) if deciding_key(c.container)

pass_path(c) := array.concat(c.pod.path, ["securityContext", deciding_key(c.pod.spec)]) if not deciding_key(c.container)

results contains r if {
	some c in containers
	runs_as_root(c.pod.spec, c.container)
	r := {
		"outcome": "fail",
		"msg": sprintf("%s runs as root (runAsUser: 0)", [describe(c)]),
		"file": c.pod.m.obj.file, "doc_index": c.pod.m.obj.doc_index,
		"path": array.concat(c.path, ["securityContext", "runAsUser"]),
	}
}

results contains r if {
	some c in containers
	not runs_as_root(c.pod.spec, c.container)
	not non_root(c.pod.spec, c.container)
	not undecidable(c.pod.spec, c.container)
	r := {
		"outcome": "fail",
		"msg": sprintf("%s sets neither runAsNonRoot: true nor a non-zero runAsUser", [describe(c)]),
		"file": c.pod.m.obj.file, "doc_index": c.pod.m.obj.doc_index, "path": c.path,
	}
}

results contains r if {
	some c in containers
	non_root(c.pod.spec, c.container)
	r := {
		"outcome": "pass",
		"msg": sprintf("%s runs as non-root", [describe(c)]),
		"file": c.pod.m.obj.file, "doc_index": c.pod.m.obj.doc_index, "path": pass_path(c),
	}
}
