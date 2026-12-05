# METADATA
# title: Storage encrypted at rest
# description: S3 buckets have server-side encryption, RDS databases have storage_encrypted = true and EBS volumes (standalone or declared on an instance) have encrypted = true.
# custom:
#   id: rego.storage_encryption
#   tags: [encryption, encrypted, at rest, storage, kms, database, bucket, s3, rds, ebs, volume, disk, pseudonymisation and encryption]
#   applies_when: "encrypt"
#   on_fail: non_compliant
package compliance.storage_encryption

import rego.v1

references(attribute, res) if contains(sprintf("%v", [attribute]), sprintf("%s.%s.", [res.type, res.name]))

bucket_encrypted(bucket) if {
	some cfg in input.terraform.resources
	cfg.type == "aws_s3_bucket_server_side_encryption_configuration"
	references(cfg.attributes.bucket, bucket)
}

bucket_encrypted(bucket) if bucket.attributes.server_side_encryption_configuration

results contains r if {
	some bucket in input.terraform.resources
	bucket.type == "aws_s3_bucket"
	bucket_encrypted(bucket)
	r := {
		"outcome": "pass",
		"msg": sprintf("%s has server-side encryption", [bucket.address]),
		"file": bucket.file, "start_line": bucket.start_line, "end_line": bucket.end_line, "path": [],
	}
}

results contains r if {
	some bucket in input.terraform.resources
	bucket.type == "aws_s3_bucket"
	not bucket_encrypted(bucket)
	r := {
		"outcome": "fail",
		"msg": sprintf("%s has no server-side encryption configuration", [bucket.address]),
		"file": bucket.file, "start_line": bucket.start_line, "end_line": bucket.end_line, "path": [],
	}
}

db_outcome(db) := "pass" if db.attributes.storage_encrypted == true

db_outcome(db) := "fail" if not db.attributes.storage_encrypted == true

results contains r if {
	some db in input.terraform.resources
	db.type in {"aws_db_instance", "aws_rds_cluster"}
	r := {
		"outcome": db_outcome(db),
		"msg": sprintf("%s storage_encrypted = %v", [db.address, object.get(db.attributes, "storage_encrypted", false)]),
		"file": db.file, "start_line": db.start_line, "end_line": db.end_line, "path": ["storage_encrypted"],
	}
}

# EBS is not encrypted by default: a volume needs encrypted = true. An instance is judged only on the block devices
# it declares; without them the root volume depends on the AMI and on the account's default encryption setting.
encrypted_outcome(device) := "pass" if device.encrypted == true

encrypted_outcome(device) := "fail" if not device.encrypted == true

results contains r if {
	some volume in input.terraform.resources
	volume.type == "aws_ebs_volume"
	r := {
		"outcome": encrypted_outcome(volume.attributes),
		"msg": sprintf("%s encrypted = %v", [volume.address, object.get(volume.attributes, "encrypted", false)]),
		"file": volume.file, "start_line": volume.start_line, "end_line": volume.end_line, "path": ["encrypted"],
	}
}

results contains r if {
	some instance in input.terraform.resources
	instance.type in {"aws_instance", "aws_launch_configuration"}
	some block in ["root_block_device", "ebs_block_device"]
	some i, device in object.get(instance.attributes, block, [])
	is_object(device)
	r := {
		"outcome": encrypted_outcome(device),
		"msg": sprintf("%s %s encrypted = %v", [instance.address, block, object.get(device, "encrypted", false)]),
		"file": instance.file, "start_line": instance.start_line, "end_line": instance.end_line,
		"path": device_path(device, block, i),
	}
}

device_path(device, block, i) := [block, i, "encrypted"] if "encrypted" in object.keys(device)

device_path(device, block, i) := [block, i] if not "encrypted" in object.keys(device)
