# Deploy no Azure (opcional)

Sobe o kanzeon em **Azure Container Apps**. Nada aqui é aplicado pelo CI.

## O que é criado

| Recurso | Para quê |
|---|---|
| Resource group `rg-kanzeon` | Agrupa tudo |
| Azure Container Registry (Basic) | Guarda as imagens `kanzeon-api` e `kanzeon-web` |
| User-assigned identity + `AcrPull` | Os apps baixam imagens do ACR sem senha |
| PostgreSQL Flexible Server 17 (B1ms) | Banco |
| Log Analytics + Container Apps Environment | Logs e ambiente dos apps |
| Container Apps `api`, `worker` e `web` | Os três serviços; `api` e `web` escalam a zero |

Custo aproximado: o Postgres B1ms é o item mais caro (algumas dezenas de dólares por mês). Os Container Apps cabem na cota gratuita mensal com pouco uso. Rode `terraform destroy` quando terminar de testar.

## Passos

```bash
cd infra/azure
cp terraform.tfvars.example terraform.tfvars   # preencha o subscription_id
az login
terraform init
terraform apply -target=azurerm_container_registry.main   # cria o ACR primeiro

# build e push das imagens
ACR=$(terraform output -raw registry)
az acr login --name ${ACR%%.*}
docker build -t $ACR/kanzeon-api:latest ../../backend && docker push $ACR/kanzeon-api:latest
docker build -t $ACR/kanzeon-web:latest ../../frontend && docker push $ACR/kanzeon-web:latest

terraform apply
terraform output urls
```

## Limitações conhecidas

- O front roda o servidor de desenvolvimento do Vite. Para produção, o ideal é um build estático servido por nginx ou Azure Static Web Apps.
- O Postgres aceita conexões de serviços do Azure pela regra `0.0.0.0`. Para isolar de verdade, use VNet integration.
- O state do Terraform fica local. Para trabalho em equipe, configure um backend em Azure Storage.
