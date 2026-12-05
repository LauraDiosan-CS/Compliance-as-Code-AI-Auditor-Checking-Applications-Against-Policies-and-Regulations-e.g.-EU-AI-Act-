package compliance.storage_rules_test

import rego.v1

import data.compliance.no_public_storage
import data.compliance.storage_encryption
import data.compliance.tls_in_transit

resource(type, name, attributes) := {
	"type": type, "name": name, "address": sprintf("%s.%s", [type, name]),
	"file": "main.tf", "start_line": 1, "end_line": 20, "attributes": attributes,
}

encryption(resources) := {[r.outcome, r.msg] | some r in storage_encryption.results with input as {"terraform": {"resources": resources}}}

test_unencrypted_ebs_volume_fails if {
	encryption([resource("aws_ebs_volume", "data", {"size": 20})]) == {["fail", "aws_ebs_volume.data encrypted = false"]}
}

test_instance_is_judged_on_the_block_devices_it_declares if {
	encryption([resource("aws_instance", "vm", {
		"root_block_device": [{"encrypted": true}],
		"ebs_block_device": [{"device_name": "/dev/sdb"}],
	})]) == {
		["pass", "aws_instance.vm root_block_device encrypted = true"],
		["fail", "aws_instance.vm ebs_block_device encrypted = false"],
	}
	encryption([resource("aws_instance", "vm", {"ami": "ami-1"})]) == set()
}

public_storage(resources) := {[r.outcome, r.msg] | some r in no_public_storage.results with input as {"terraform": {"resources": resources}}}

test_gcs_bucket_opened_to_all_users_fails if {
	bucket := resource("google_storage_bucket", "site", {"name": "site"})
	binding := resource("google_storage_bucket_iam_binding", "public", {
		"bucket": "${google_storage_bucket.site.name}", "role": "roles/storage.objectViewer",
		"members": ["allUsers", "allAuthenticatedUsers"],
	})
	public_storage([bucket, binding]) == {
		["fail", "google_storage_bucket_iam_binding.public makes a Cloud Storage bucket public (members = allUsers)"],
		["fail", "google_storage_bucket_iam_binding.public makes a Cloud Storage bucket public (members = allAuthenticatedUsers)"],
	}
}

test_gcs_bucket_without_public_grant_passes if {
	bucket := resource("google_storage_bucket", "data", {"name": "data"})
	reader := resource("google_storage_bucket_iam_member", "reader", {
		"bucket": "${google_storage_bucket.data.name}", "member": "serviceAccount:app@p.iam.gserviceaccount.com",
	})
	public_storage([bucket, reader]) == {["pass", "google_storage_bucket.data grants no access to allUsers or allAuthenticatedUsers"]}
}

ingress(spec, helm) := {
	"kind": "Ingress", "name": "web", "file": "ingress.yaml", "doc_index": 0, "helm_template": helm,
	"doc": {"kind": "Ingress", "spec": spec},
}

tls(objects) := {r.outcome | some r in tls_in_transit.results with input as {"kubernetes": {"objects": objects}}}

test_tls_of_a_helm_ingress_depends_on_values if {
	tls([ingress({"tls": [{"hosts": ["__helm_template__"]}], "rules": []}, true)]) == set()
	tls([ingress({"rules": []}, true)]) == {"fail"}
	tls([ingress({"tls": [{"hosts": ["example.com"]}], "rules": []}, false)]) == {"pass"}
}
