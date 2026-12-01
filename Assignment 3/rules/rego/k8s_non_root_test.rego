package compliance.k8s_non_root_test

import rego.v1

import data.compliance.k8s_non_root

results_for(objects) := results if {
	results := k8s_non_root.results with input as {"kubernetes": {"objects": objects}}
}

manifest(doc) := {"kind": doc.kind, "name": "x", "file": "k8s.yaml", "doc_index": 0, "doc": doc}

pod(spec) := manifest({"kind": "Pod", "metadata": {"name": "p"}, "spec": spec})

outcomes(results) := {r.outcome | some r in results}

test_init_container_running_as_root_fails if {
	results := results_for([pod({
		"securityContext": {"runAsNonRoot": true},
		"containers": [{"name": "app"}],
		"initContainers": [{"name": "setup", "securityContext": {"runAsUser": 0}}],
	})])
	some r in results
	r.outcome == "fail"
	r.msg == "Pod/p init container setup runs as root (runAsUser: 0)"
	r.path == ["spec", "initContainers", 0, "securityContext", "runAsUser"]
}

test_non_zero_uid_without_run_as_non_root_passes if {
	results := results_for([pod({"containers": [{"name": "app", "securityContext": {"runAsUser": 1000}}]})])
	outcomes(results) == {"pass"}
	some r in results
	r.path == ["spec", "containers", 0, "securityContext", "runAsUser"]
}

test_pod_level_setting_is_cited_when_the_container_sets_nothing if {
	results := results_for([pod({"securityContext": {"runAsNonRoot": true}, "containers": [{"name": "app"}]})])
	some r in results
	r.outcome == "pass"
	r.path == ["spec", "securityContext", "runAsNonRoot"]
}

test_missing_security_context_fails if {
	outcomes(results_for([pod({"containers": [{"name": "app"}]})])) == {"fail"}
}

test_helm_values_are_undecidable if {
	count(results_for([pod({"containers": [{"name": "app", "securityContext": {"__helm_template__": true}}]})])) == 0
	count(results_for([pod({"securityContext": {"__helm_template__": true}, "containers": [{"name": "app"}]})])) == 0
	count(results_for([pod({"containers": [{"name": "app", "securityContext": {"runAsUser": "__helm_template__"}}]})])) == 0
}

test_cluster_service_version_deployments_are_checked if {
	csv := manifest({"kind": "ClusterServiceVersion", "metadata": {"name": "op.v1"}, "spec": {"install": {"spec": {
		"deployments": [{"name": "manager", "spec": {"template": {"spec": {"containers": [{"name": "manager"}]}}}}],
	}}}})
	some r in results_for([csv])
	r.outcome == "fail"
	r.path == ["spec", "install", "spec", "deployments", 0, "spec", "template", "spec", "containers", 0]
}

test_objects_nested_in_a_list_are_checked if {
	deployment := {"kind": "Deployment", "metadata": {"name": "web"}, "spec": {"template": {"spec": {
		"containers": [{"name": "web", "securityContext": {"runAsNonRoot": true}}],
	}}}}
	some r in results_for([manifest({"kind": "List", "items": [deployment]})])
	r.outcome == "pass"
	r.path == ["items", 0, "spec", "template", "spec", "containers", 0, "securityContext", "runAsNonRoot"]
}
