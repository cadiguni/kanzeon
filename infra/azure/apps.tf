locals {
  registry     = azurerm_container_registry.main.login_server
  database_url = "postgresql+psycopg://${azurerm_postgresql_flexible_server.main.administrator_login}:${random_password.db.result}@${azurerm_postgresql_flexible_server.main.fqdn}:5432/${azurerm_postgresql_flexible_server_database.main.name}?sslmode=require"

  # O endereço de cada app é previsível: <nome>.<domínio do ambiente>
  domain  = azurerm_container_app_environment.main.default_domain
  api_url = "https://ca-${var.prefix}-api.${local.domain}"
  web_url = "https://ca-${var.prefix}-web.${local.domain}"

  backend_env = {
    FAVORITE_TEAM            = var.favorite_team
    COLLECT_INTERVAL_MINUTES = "30"
    CORS_ORIGINS             = local.web_url
  }

  apps = {
    api = {
      image   = "${local.registry}/kanzeon-api:${var.image_tag}"
      command = ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
      port    = 8000
      env     = local.backend_env
    }
    worker = {
      image   = "${local.registry}/kanzeon-api:${var.image_tag}"
      command = ["python", "-m", "app.worker"]
      port    = null
      env     = local.backend_env
    }
    web = {
      image   = "${local.registry}/kanzeon-web:${var.image_tag}"
      command = null
      port    = 5173
      env = {
        VITE_API_URL  = local.api_url
        ALLOWED_HOSTS = "ca-${var.prefix}-web.${local.domain}"
      }
    }
  }
}

resource "azurerm_container_app" "app" {
  for_each = local.apps

  name                         = "ca-${var.prefix}-${each.key}"
  container_app_environment_id = azurerm_container_app_environment.main.id
  resource_group_name          = azurerm_resource_group.main.name
  revision_mode                = "Single"
  tags                         = local.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.apps.id]
  }

  registry {
    server   = local.registry
    identity = azurerm_user_assigned_identity.apps.id
  }

  secret {
    name  = "database-url"
    value = local.database_url
  }

  template {
    min_replicas = each.key == "worker" ? 1 : 0
    max_replicas = 1

    container {
      name    = each.key
      image   = each.value.image
      command = each.value.command
      cpu     = 0.25
      memory  = "0.5Gi"

      env {
        name        = "DATABASE_URL"
        secret_name = "database-url"
      }

      dynamic "env" {
        for_each = each.value.env
        content {
          name  = env.key
          value = env.value
        }
      }
    }
  }

  dynamic "ingress" {
    for_each = each.value.port == null ? [] : [each.value.port]
    content {
      external_enabled = true
      target_port      = ingress.value

      traffic_weight {
        latest_revision = true
        percentage      = 100
      }
    }
  }

  depends_on = [azurerm_role_assignment.acr_pull]
}
