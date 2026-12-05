# METADATA
# title: Encryption in transit (TLS) on public endpoints
# description: Load balancer listeners use HTTPS/TLS (or redirect HTTP to HTTPS) and Kubernetes Ingresses define TLS.
# custom:
#   id: rego.tls_in_transit
#   tags: [tls, https, in transit, encryption in transit, load balancer, listener, ingress]
#   applies_when: "in transit|\\btls\\b|https"
#   on_fail: non_compliant
package compliance.tls_in_transit

import rego.v1

secure_listener(l) if l.attributes.protocol in {"HTTPS", "TLS"}

secure_listener(l) if {
	some action in object.get(l.attributes, "default_action", [])
	action.type == "redirect"
	some redirect in object.get(action, "redirect", [])
	redirect.protocol == "HTTPS"
}

results contains r if {
	some l in input.terraform.resources
	l.type in {"aws_lb_listener", "aws_alb_listener"}
	r := {
		"outcome": listener_outcome(l),
		"msg": sprintf("%s protocol %v", [l.address, object.get(l.attributes, "protocol", "HTTP")]),
		"file": l.file, "start_line": l.start_line, "end_line": l.end_line, "path": ["protocol"],
	}
}

listener_outcome(l) := "pass" if secure_listener(l)

listener_outcome(l) := "fail" if not secure_listener(l)

results contains r if {
	some obj in input.kubernetes.objects
	obj.kind == "Ingress"
	not helm_tls(obj)
	r := {
		"outcome": ingress_outcome(obj),
		"msg": sprintf("Ingress %s %s", [obj.name, ingress_msg(obj)]),
		"file": obj.file, "doc_index": obj.doc_index, "path": ["spec"],
	}
}

# In a Helm template the tls section is usually conditional on values that are not in the file: undecidable.
# Without any tls section no value can enable TLS, so that case is still a violation.
helm_tls(obj) if {
	object.get(obj, "helm_template", false) == true
	"tls" in object.keys(object.get(obj.doc, "spec", {}))
}

ingress_outcome(obj) := "pass" if count(object.get(obj.doc.spec, "tls", [])) > 0

ingress_outcome(obj) := "fail" if count(object.get(obj.doc.spec, "tls", [])) == 0

ingress_msg(obj) := "defines TLS" if count(object.get(obj.doc.spec, "tls", [])) > 0

ingress_msg(obj) := "has no TLS section" if count(object.get(obj.doc.spec, "tls", [])) == 0
