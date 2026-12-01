# METADATA
# title: Personal data storage has an expiry (lifecycle) rule
# description: S3 buckets tagged data_classification = personal have a lifecycle configuration that expires objects.
# custom:
#   id: rego.data_lifecycle
#   tags: [storage limitation, retention, lifecycle, expiration, delete, personal data, bucket]
#   applies_when: "no longer than is necessary|storage limitation|retention period|deleted? after|kept .{0,40}no longer"
#   on_fail: gap
package compliance.data_lifecycle

import rego.v1

references(attribute, res) if contains(sprintf("%v", [attribute]), sprintf("%s.%s.", [res.type, res.name]))

personal(bucket) if bucket.attributes.tags.data_classification == "personal"

expires(bucket) if {
	some cfg in input.terraform.resources
	cfg.type == "aws_s3_bucket_lifecycle_configuration"
	references(cfg.attributes.bucket, bucket)
	some rule in cfg.attributes.rule
	rule.status == "Enabled"
	count(object.get(rule, "expiration", [])) > 0
}

results contains r if {
	some bucket in input.terraform.resources
	bucket.type == "aws_s3_bucket"
	personal(bucket)
	expires(bucket)
	r := {
		"outcome": "pass",
		"msg": sprintf("%s (personal data) expires objects through a lifecycle rule", [bucket.address]),
		"file": bucket.file, "start_line": bucket.start_line, "end_line": bucket.end_line, "path": ["tags", "data_classification"],
	}
}

results contains r if {
	some bucket in input.terraform.resources
	bucket.type == "aws_s3_bucket"
	personal(bucket)
	not expires(bucket)
	r := {
		"outcome": "fail",
		"msg": sprintf("%s holds personal data but has no expiring lifecycle rule", [bucket.address]),
		"file": bucket.file, "start_line": bucket.start_line, "end_line": bucket.end_line, "path": ["tags", "data_classification"],
	}
}
