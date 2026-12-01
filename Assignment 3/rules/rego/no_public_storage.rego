# METADATA
# title: No publicly accessible object storage
# description: S3 buckets block all public access and do not use public ACLs; Google Cloud Storage buckets grant nothing to allUsers or allAuthenticatedUsers.
# custom:
#   id: rego.no_public_storage
#   tags: [public access, bucket, s3, gcs, cloud storage, acl, allUsers, public-read, confidentiality, access control]
#   applies_when: "public(ly)? (read|access|readable)|bucket"
#   on_fail: non_compliant
package compliance.no_public_storage

import rego.v1

public_acls := {"public-read", "public-read-write", "authenticated-read"}

references(attribute, res) if contains(sprintf("%v", [attribute]), sprintf("%s.%s.", [res.type, res.name]))

fully_blocked(bucket) if {
	some block in input.terraform.resources
	block.type == "aws_s3_bucket_public_access_block"
	references(block.attributes.bucket, bucket)
	block.attributes.block_public_acls == true
	block.attributes.block_public_policy == true
	block.attributes.ignore_public_acls == true
	block.attributes.restrict_public_buckets == true
}

public_acl(bucket) if bucket.attributes.acl in public_acls

public_acl(bucket) if {
	some acl in input.terraform.resources
	acl.type == "aws_s3_bucket_acl"
	references(acl.attributes.bucket, bucket)
	acl.attributes.acl in public_acls
}

results contains r if {
	some bucket in input.terraform.resources
	bucket.type == "aws_s3_bucket"
	fully_blocked(bucket)
	not public_acl(bucket)
	r := {
		"outcome": "pass",
		"msg": sprintf("%s blocks all public access", [bucket.address]),
		"file": bucket.file, "start_line": bucket.start_line, "end_line": bucket.end_line, "path": [],
	}
}

results contains r if {
	some bucket in input.terraform.resources
	bucket.type == "aws_s3_bucket"
	not fully_blocked(bucket)
	r := {
		"outcome": "fail",
		"msg": sprintf("%s has no complete aws_s3_bucket_public_access_block", [bucket.address]),
		"file": bucket.file, "start_line": bucket.start_line, "end_line": bucket.end_line, "path": [],
	}
}

results contains r if {
	some bucket in input.terraform.resources
	bucket.type == "aws_s3_bucket"
	public_acl(bucket)
	r := {
		"outcome": "fail",
		"msg": sprintf("%s uses a public ACL", [bucket.address]),
		"file": bucket.file, "start_line": bucket.start_line, "end_line": bucket.end_line, "path": ["acl"],
	}
}

# Google Cloud Storage: a bucket is private unless an IAM grant or an ACL opens it to everyone.
public_members := {"allUsers", "allAuthenticatedUsers"}

public_gcs_acls := {"publicRead", "publicReadWrite"}

as_array(value) := value if is_array(value)

as_array(value) := [value] if not is_array(value)

# Grants that open a bucket to everyone: the resource, the attribute that opens it and its value.
public_grants contains {"res": res, "attribute": "member", "value": res.attributes.member} if {
	some res in input.terraform.resources
	res.type == "google_storage_bucket_iam_member"
	res.attributes.member in public_members
}

public_grants contains {"res": res, "attribute": "members", "value": member} if {
	some res in input.terraform.resources
	res.type == "google_storage_bucket_iam_binding"
	some member in as_array(object.get(res.attributes, "members", []))
	member in public_members
}

public_grants contains {"res": res, "attribute": "predefined_acl", "value": res.attributes.predefined_acl} if {
	some res in input.terraform.resources
	res.type == "google_storage_bucket_acl"
	res.attributes.predefined_acl in public_gcs_acls
}

public_grants contains {"res": res, "attribute": "role_entity", "value": entity} if {
	some res in input.terraform.resources
	res.type == "google_storage_bucket_acl"
	some entity in as_array(object.get(res.attributes, "role_entity", []))
	some member in public_members
	endswith(sprintf("%v", [entity]), concat(":", ["", member]))
}

results contains r if {
	some grant in public_grants
	res := grant.res
	r := {
		"outcome": "fail",
		"msg": sprintf("%s makes a Cloud Storage bucket public (%s = %v)", [res.address, grant.attribute, grant.value]),
		"file": res.file, "start_line": res.start_line, "end_line": res.end_line, "path": [grant.attribute],
	}
}

opened(bucket) if {
	some grant in public_grants
	references(grant.res.attributes.bucket, bucket)
}

results contains r if {
	some bucket in input.terraform.resources
	bucket.type == "google_storage_bucket"
	not opened(bucket)
	r := {
		"outcome": "pass",
		"msg": sprintf("%s grants no access to allUsers or allAuthenticatedUsers", [bucket.address]),
		"file": bucket.file, "start_line": bucket.start_line, "end_line": bucket.end_line, "path": [],
	}
}
