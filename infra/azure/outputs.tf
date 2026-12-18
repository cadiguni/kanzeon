output "registry" {
  description = "Login server do ACR, para dar push nas imagens."
  value       = azurerm_container_registry.main.login_server
}

output "urls" {
  description = "Endereços públicos da API e do front."
  value = {
    for name, app in azurerm_container_app.app :
    name => "https://${app.ingress[0].fqdn}" if length(app.ingress) > 0
  }
}
