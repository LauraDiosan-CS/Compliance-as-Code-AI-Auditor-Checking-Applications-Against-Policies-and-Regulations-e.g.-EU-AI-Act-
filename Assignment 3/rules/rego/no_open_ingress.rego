# METADATA
# title: No unrestricted network ingress
# description: AWS security groups, Azure network security groups and Google Cloud firewalls do not accept traffic from the whole internet (0.0.0.0/0, ::/0, * or Internet), except HTTP/HTTPS (ports 80 and 443).
# custom:
#   id: rego.no_open_ingress
#   tags: [network, ingress, security group, network security group, nsg, firewall, cidr, 0.0.0.0/0, azure, gcp, unauthorised access, confidentiality, integrity]
#   applies_when: "ingress|security group|firewall|unauthori[sz]ed (access|third parties)|confidentiality, integrity|reachable from the public internet|resilien"
#   on_fail: non_compliant
package compliance.no_open_ingress

import rego.v1

open_cidrs := {"0.0.0.0/0", "::/0"}

cidr_attributes := ["cidr_blocks", "ipv6_cidr_blocks", "cidr_ipv4", "cidr_ipv6"]

web_port(rule) if {
	rule.from_port >= 80
	rule.to_port <= 80
}

web_port(rule) if {
	rule.from_port >= 443
	rule.to_port <= 443
}

open_value(value) if value in open_cidrs

open_value(value) if {
	is_array(value)
	some cidr in value
	cidr in open_cidrs
}

# Attributes through which an ingress rule opens non-web ports to the whole internet.
exposing(rule) := [attribute |
	some attribute in cidr_attributes
	open_value(object.get(rule, attribute, []))
	not web_port(rule)
]

ports(rule) := sprintf("%v-%v", [object.get(rule, "from_port", "any"), object.get(rule, "to_port", "any")])

# Ingress rules declared as separate resources (the pattern recommended since AWS provider v5).
standalone_ingress(res) if {
	res.type == "aws_security_group_rule"
	object.get(res.attributes, "type", "") == "ingress"
}

standalone_ingress(res) if res.type == "aws_vpc_security_group_ingress_rule"

attached(rule_res, sg) if {
	contains(object.get(rule_res.attributes, "security_group_id", ""), sprintf("aws_security_group.%s.", [sg.name]))
}

results contains r if {
	some sg in input.terraform.resources
	sg.type == "aws_security_group"
	some i, rule in object.get(sg.attributes, "ingress", [])
	some attribute in exposing(rule)
	r := {
		"outcome": "fail",
		"msg": sprintf("%s allows ports %s from the whole internet", [sg.address, ports(rule)]),
		"file": sg.file, "start_line": sg.start_line, "end_line": sg.end_line, "path": ["ingress", i, attribute],
	}
}

results contains r if {
	some res in input.terraform.resources
	standalone_ingress(res)
	some attribute in exposing(res.attributes)
	r := {
		"outcome": "fail",
		"msg": sprintf("%s allows ports %s from the whole internet", [res.address, ports(res.attributes)]),
		"file": res.file, "start_line": res.start_line, "end_line": res.end_line, "path": [attribute],
	}
}

results contains r if {
	some sg in input.terraform.resources
	sg.type == "aws_security_group"
	count([rule | some rule in object.get(sg.attributes, "ingress", []); count(exposing(rule)) > 0]) == 0
	count([res |
		some res in input.terraform.resources
		standalone_ingress(res)
		attached(res, sg)
		count(exposing(res.attributes)) > 0
	]) == 0
	r := {
		"outcome": "pass",
		"msg": sprintf("%s has no unrestricted non-web ingress", [sg.address]),
		"file": sg.file, "start_line": sg.start_line, "end_line": sg.end_line, "path": [],
	}
}

results contains r if {
	some res in input.terraform.resources
	standalone_ingress(res)
	count(exposing(res.attributes)) == 0
	r := {
		"outcome": "pass",
		"msg": sprintf("%s does not open non-web ports to the internet", [res.address]),
		"file": res.file, "start_line": res.start_line, "end_line": res.end_line, "path": [],
	}
}

as_array(value) := value if is_array(value)

as_array(value) := [value] if not is_array(value)

web_port_values := {"80", "443"}

web_only(ports) if {
	count(ports) > 0
	every port in ports {
		port in web_port_values
	}
}

# Azure network security groups: inline security_rule blocks and standalone azurerm_network_security_rule resources.
azure_open_sources := {"*", "0.0.0.0/0", "::/0", "internet", "any"}

azure_ports(rule) := [sprintf("%v", [port]) |
	some attribute in ["destination_port_range", "destination_port_ranges"]
	some port in as_array(object.get(rule, attribute, []))
]

azure_exposing(rule) := [attribute |
	lower(object.get(rule, "direction", "")) == "inbound"
	lower(object.get(rule, "access", "")) == "allow"
	not web_only(azure_ports(rule))
	some attribute in ["source_address_prefix", "source_address_prefixes"]
	some source in as_array(object.get(rule, attribute, []))
	lower(sprintf("%v", [source])) in azure_open_sources
]

azure_rule_ports(rule) := concat(",", azure_ports(rule)) if count(azure_ports(rule)) > 0

azure_rule_ports(rule) := "any" if count(azure_ports(rule)) == 0

nsg_rules(nsg) := [rule | some rule in as_array(object.get(nsg.attributes, "security_rule", [])); is_object(rule)]

attached_nsg_rule(rule_res, nsg) if {
	contains(object.get(rule_res.attributes, "network_security_group_name", ""), sprintf("azurerm_network_security_group.%s.", [nsg.name]))
}

results contains r if {
	some nsg in input.terraform.resources
	nsg.type == "azurerm_network_security_group"
	some i, rule in nsg_rules(nsg)
	some attribute in azure_exposing(rule)
	r := {
		"outcome": "fail",
		"msg": sprintf("%s rule %v allows ports %s from the whole internet", [nsg.address, object.get(rule, "name", i), azure_rule_ports(rule)]),
		"file": nsg.file, "start_line": nsg.start_line, "end_line": nsg.end_line, "path": ["security_rule", i, attribute],
	}
}

results contains r if {
	some res in input.terraform.resources
	res.type == "azurerm_network_security_rule"
	some attribute in azure_exposing(res.attributes)
	r := {
		"outcome": "fail",
		"msg": sprintf("%s allows ports %s from the whole internet", [res.address, azure_rule_ports(res.attributes)]),
		"file": res.file, "start_line": res.start_line, "end_line": res.end_line, "path": [attribute],
	}
}

results contains r if {
	some nsg in input.terraform.resources
	nsg.type == "azurerm_network_security_group"
	count([rule | some rule in nsg_rules(nsg); count(azure_exposing(rule)) > 0]) == 0
	count([res |
		some res in input.terraform.resources
		res.type == "azurerm_network_security_rule"
		attached_nsg_rule(res, nsg)
		count(azure_exposing(res.attributes)) > 0
	]) == 0
	r := {
		"outcome": "pass",
		"msg": sprintf("%s has no unrestricted non-web inbound rule", [nsg.address]),
		"file": nsg.file, "start_line": nsg.start_line, "end_line": nsg.end_line, "path": [],
	}
}

results contains r if {
	some res in input.terraform.resources
	res.type == "azurerm_network_security_rule"
	count(azure_exposing(res.attributes)) == 0
	r := {
		"outcome": "pass",
		"msg": sprintf("%s does not open non-web ports to the internet", [res.address]),
		"file": res.file, "start_line": res.start_line, "end_line": res.end_line, "path": [],
	}
}

# Google Cloud firewall rules: ingress is the default direction; an allow block without ports opens every port.
gcp_allows(fw) := [block | some block in as_array(object.get(fw.attributes, "allow", [])); is_object(block)]

gcp_ports(fw) := [sprintf("%v", [port]) | some block in gcp_allows(fw); some port in as_array(object.get(block, "ports", []))]

gcp_all_ports(fw) if {
	some block in gcp_allows(fw)
	count(as_array(object.get(block, "ports", []))) == 0
}

gcp_exposing(fw) if {
	upper(object.get(fw.attributes, "direction", "INGRESS")) == "INGRESS"
	not object.get(fw.attributes, "disabled", false) == true
	count(gcp_allows(fw)) > 0
	some cidr in as_array(object.get(fw.attributes, "source_ranges", []))
	cidr in open_cidrs
	not gcp_web_only(fw)
}

gcp_web_only(fw) if {
	not gcp_all_ports(fw)
	web_only(gcp_ports(fw))
}

gcp_rule_ports(fw) := "all" if gcp_all_ports(fw)

gcp_rule_ports(fw) := concat(",", gcp_ports(fw)) if not gcp_all_ports(fw)

results contains r if {
	some fw in input.terraform.resources
	fw.type == "google_compute_firewall"
	gcp_exposing(fw)
	r := {
		"outcome": "fail",
		"msg": sprintf("%s allows ports %s from the whole internet", [fw.address, gcp_rule_ports(fw)]),
		"file": fw.file, "start_line": fw.start_line, "end_line": fw.end_line, "path": ["source_ranges"],
	}
}

results contains r if {
	some fw in input.terraform.resources
	fw.type == "google_compute_firewall"
	not gcp_exposing(fw)
	r := {
		"outcome": "pass",
		"msg": sprintf("%s does not open non-web ports to the internet", [fw.address]),
		"file": fw.file, "start_line": fw.start_line, "end_line": fw.end_line, "path": [],
	}
}
