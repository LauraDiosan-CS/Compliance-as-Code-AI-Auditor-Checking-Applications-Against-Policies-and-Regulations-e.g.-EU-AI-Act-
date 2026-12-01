# METADATA
# title: Databases are not publicly accessible
# description: RDS instances and clusters set publicly_accessible = false.
# custom:
#   id: rego.db_not_public
#   tags: [database, rds, publicly accessible, public internet, confidentiality, unauthorised access]
#   applies_when: "databases?.{0,60}(public|internet|reachable)|reachable from the public internet|unauthori[sz]ed (access|third parties)|confidentiality, integrity"
#   on_fail: non_compliant
package compliance.db_not_public

import rego.v1

results contains r if {
	some db in input.terraform.resources
	db.type in {"aws_db_instance", "aws_rds_cluster_instance"}
	db.attributes.publicly_accessible == true
	r := {
		"outcome": "fail",
		"msg": sprintf("%s is publicly accessible", [db.address]),
		"file": db.file, "start_line": db.start_line, "end_line": db.end_line, "path": ["publicly_accessible"],
	}
}

results contains r if {
	some db in input.terraform.resources
	db.type in {"aws_db_instance", "aws_rds_cluster_instance"}
	not db.attributes.publicly_accessible == true
	r := {
		"outcome": "pass",
		"msg": sprintf("%s is not publicly accessible", [db.address]),
		"file": db.file, "start_line": db.start_line, "end_line": db.end_line, "path": ["publicly_accessible"],
	}
}
