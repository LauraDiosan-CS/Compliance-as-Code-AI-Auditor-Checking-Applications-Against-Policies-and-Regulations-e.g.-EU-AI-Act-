# METADATA
# title: Container images run as a non-root user
# description: The final stage of each Dockerfile switches to a non-root USER before the entrypoint.
# custom:
#   id: rego.docker_non_root
#   tags: [docker, dockerfile, container image, root, non-root, USER]
#   applies_when: "\\broot\\b|non-root|containers?"
#   on_fail: non_compliant
package compliance.docker_non_root

import rego.v1

root_users := {"root", "0", "0:0", "root:root"}

from_lines(file) := [i.line | some i in file.instructions; i.instruction == "FROM"]

# Only the last stage of a multi-stage build becomes the image that runs.
final_stage_line(file) := max(from_lines(file)) if count(from_lines(file)) > 0

final_stage_line(file) := 0 if count(from_lines(file)) == 0

user_lines(file) := [i |
	some i in file.instructions
	i.instruction == "USER"
	i.line > final_stage_line(file)
]

results contains r if {
	some file in input.docker.files
	users := user_lines(file)
	count(users) > 0
	last := users[count(users) - 1]
	not last.value in root_users
	r := {
		"outcome": "pass",
		"msg": sprintf("%s runs as USER %s", [file.file, last.value]),
		"file": file.file, "line": last.line,
	}
}

results contains r if {
	some file in input.docker.files
	users := user_lines(file)
	count(users) > 0
	last := users[count(users) - 1]
	last.value in root_users
	r := {"outcome": "fail", "msg": sprintf("%s runs as root", [file.file]), "file": file.file, "line": last.line}
}

results contains r if {
	some file in input.docker.files
	count(user_lines(file)) == 0
	count(file.instructions) > 0
	line := max([final_stage_line(file), file.instructions[0].line])
	r := {
		"outcome": "fail",
		"msg": sprintf("the final stage of %s never sets USER, so the container runs as root", [file.file]),
		"file": file.file, "line": line,
	}
}
