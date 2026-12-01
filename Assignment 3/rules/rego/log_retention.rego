# METADATA
# title: Log retention of at least 180 days
# description: Log groups and log workspaces keep log events for at least 180 days (six months).
# custom:
#   id: rego.log_retention
#   tags: [logging, logs, retention, retain, kept, record-keeping, audit log, six months, 180 days]
#   applies_when: "\\blogs?\\b.{0,120}(retain|retention|kept|keep|period|days|months)|(retain|retention|kept|keep).{0,80}\\blogs?\\b"
#   on_fail: non_compliant
package compliance.log_retention

import rego.v1

min_days := 180

retention_attribute := {
	"aws_cloudwatch_log_group": "retention_in_days",
	"azurerm_log_analytics_workspace": "retention_in_days",
	"google_logging_project_bucket_config": "retention_days",
}

# Retention applied when the attribute is unset (or 0). Only CloudWatch treats that as "never expire" (0);
# Azure Log Analytics and Google Cloud Logging buckets fall back to 30 days.
default_days := {
	"aws_cloudwatch_log_group": 0,
	"azurerm_log_analytics_workspace": 30,
	"google_logging_project_bucket_config": 30,
}

effective_days(res_type, days) := default_days[res_type] if days == 0

effective_days(_, days) := days if days != 0

never_expires(res_type, days) if {
	res_type == "aws_cloudwatch_log_group"
	days == 0
}

outcome(res_type, days) := "pass" if never_expires(res_type, days)

outcome(_, days) := "pass" if days >= min_days

outcome(res_type, days) := "fail" if {
	not never_expires(res_type, days)
	days < min_days
}

describe(res, days) := sprintf("%s never expires its logs (retention 0 / unset)", [res.address]) if {
	never_expires(res.type, days)
}

describe(res, days) := sprintf("%s keeps logs for %v days (minimum %v)", [res.address, days, min_days]) if {
	not never_expires(res.type, days)
}

results contains r if {
	some res in input.terraform.resources
	attribute := retention_attribute[res.type]
	configured := object.get(res.attributes, attribute, 0)
	is_number(configured)
	days := effective_days(res.type, configured)
	r := {
		"outcome": outcome(res.type, days),
		"msg": describe(res, days),
		"file": res.file,
		"start_line": res.start_line,
		"end_line": res.end_line,
		"path": [attribute],
	}
}
