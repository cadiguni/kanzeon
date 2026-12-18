variable "subscription_id" {
  description = "ID da assinatura do Azure onde tudo vai ser criado."
  type        = string
}

variable "location" {
  description = "Região do Azure."
  type        = string
  default     = "brazilsouth"
}

variable "prefix" {
  description = "Prefixo dos nomes dos recursos."
  type        = string
  default     = "kanzeon"
}

variable "image_tag" {
  description = "Tag das imagens no Azure Container Registry."
  type        = string
  default     = "latest"
}

variable "favorite_team" {
  description = "Time do coração mostrado na aba própria."
  type        = string
  default     = "Grêmio"
}
