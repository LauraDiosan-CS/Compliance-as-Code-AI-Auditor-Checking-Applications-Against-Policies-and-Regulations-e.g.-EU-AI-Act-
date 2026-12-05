package compliance.no_open_ingress_test

import rego.v1

import data.compliance.no_open_ingress

resource(type, name, attributes) := {
	"type": type, "name": name, "address": sprintf("%s.%s", [type, name]),
	"file": "main.tf", "start_line": 1, "end_line": 20, "attributes": attributes,
}

results_for(resources) := results if {
	results := no_open_ingress.results with input as {"terraform": {"resources": resources}}
}

azure_rule(name, source, ports) := {
	"name": name, "direction": "Inbound", "access": "Allow", "protocol": "Tcp",
	"source_address_prefix": source, "destination_port_range": ports,
}

test_azure_nsg_rule_opening_ssh_to_the_internet_fails if {
	nsg := resource("azurerm_network_security_group", "web", {"security_rule": [
		azure_rule("https", "Internet", "443"),
		azure_rule("ssh", "*", "22"),
	]})
	results := results_for([nsg])
	{r.outcome | some r in results} == {"fail"}
	some r in results
	r.msg == "azurerm_network_security_group.web rule ssh allows ports 22 from the whole internet"
	r.path == ["security_rule", 1, "source_address_prefix"]
}

test_azure_nsg_with_web_ports_or_internal_sources_passes if {
	nsg := resource("azurerm_network_security_group", "web", {"security_rule": [
		azure_rule("https", "Internet", "443"),
		azure_rule("internal", "VirtualNetwork", "*"),
		object.union(azure_rule("deny", "*", "*"), {"access": "Deny"}),
	]})
	{r.outcome | some r in results_for([nsg])} == {"pass"}
}

test_standalone_azure_rule_fails_and_its_nsg_does_not_pass if {
	nsg := resource("azurerm_network_security_group", "app", {})
	rdp := resource("azurerm_network_security_rule", "rdp", {
		"direction": "Inbound", "access": "Allow", "source_address_prefixes": ["0.0.0.0/0"],
		"destination_port_ranges": ["3389"],
		"network_security_group_name": "${azurerm_network_security_group.app.name}",
	})
	{[r.outcome, r.msg] | some r in results_for([nsg, rdp])} == {[
		"fail",
		"azurerm_network_security_rule.rdp allows ports 3389 from the whole internet",
	]}
}

firewall(attributes) := resource("google_compute_firewall", "fw", object.union({"source_ranges": ["0.0.0.0/0"]}, attributes))

test_gcp_firewall_opening_ssh_fails if {
	some r in results_for([firewall({"allow": [{"protocol": "tcp", "ports": ["22"]}]})])
	r.outcome == "fail"
	r.path == ["source_ranges"]
}

test_gcp_firewall_without_ports_opens_everything if {
	some r in results_for([firewall({"allow": [{"protocol": "tcp"}]})])
	r.msg == "google_compute_firewall.fw allows ports all from the whole internet"
}

test_gcp_firewall_web_only_disabled_or_egress_passes if {
	every attributes in [
		{"allow": [{"protocol": "tcp", "ports": ["80", "443"]}]},
		{"allow": [{"protocol": "tcp", "ports": ["22"]}], "disabled": true},
		{"allow": [{"protocol": "tcp", "ports": ["22"]}], "direction": "EGRESS"},
		{"allow": [{"protocol": "tcp", "ports": ["22"]}], "source_ranges": ["10.0.0.0/8"]},
	] {
		{r.outcome | some r in results_for([firewall(attributes)])} == {"pass"}
	}
}
