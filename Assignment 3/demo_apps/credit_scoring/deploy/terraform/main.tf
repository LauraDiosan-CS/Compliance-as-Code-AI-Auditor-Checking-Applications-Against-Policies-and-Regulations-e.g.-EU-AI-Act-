terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}

provider "azurerm" {
  features {}
}

resource "azurerm_resource_group" "credit" {
  name     = "rg-creditpilot-prod"
  location = "westeurope"
}

resource "azurerm_log_analytics_workspace" "outcomes" {
  name                = "law-creditpilot-outcomes"
  location            = azurerm_resource_group.credit.location
  resource_group_name = azurerm_resource_group.credit.name
  sku                 = "PerGB2018"
  retention_in_days   = 90
}

resource "azurerm_storage_account" "documents" {
  name                              = "stcreditpilotdocs"
  resource_group_name               = azurerm_resource_group.credit.name
  location                          = azurerm_resource_group.credit.location
  account_tier                      = "Standard"
  account_replication_type          = "GRS"
  min_tls_version                   = "TLS1_2"
  https_traffic_only_enabled        = true
  infrastructure_encryption_enabled = true
  public_network_access_enabled     = false

  tags = {
    data_classification = "personal"
  }
}

resource "azurerm_storage_management_policy" "documents" {
  storage_account_id = azurerm_storage_account.documents.id

  rule {
    name    = "erase-loan-documents"
    enabled = true

    filters {
      blob_types = ["blockBlob"]
    }

    actions {
      base_blob {
        delete_after_days_since_modification_greater_than = 730
      }
    }
  }
}

resource "azurerm_postgresql_flexible_server" "applications" {
  name                          = "psql-creditpilot"
  resource_group_name           = azurerm_resource_group.credit.name
  location                      = azurerm_resource_group.credit.location
  version                       = "16"
  sku_name                      = "GP_Standard_D2s_v3"
  storage_mb                    = 65536
  public_network_access_enabled = true
}

resource "azurerm_postgresql_flexible_server_firewall_rule" "anywhere" {
  name             = "allow-all"
  server_id        = azurerm_postgresql_flexible_server.applications.id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "255.255.255.255"
}
