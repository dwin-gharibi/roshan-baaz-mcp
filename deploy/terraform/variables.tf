variable "kubeconfig_path" {
  description = "Path to the kubeconfig file."
  type        = string
  default     = "~/.kube/config"
}

variable "kube_context" {
  description = "kubeconfig context to use (empty = current-context)."
  type        = string
  default     = ""
}

variable "namespace" {
  description = "Namespace to deploy roshan-baaz-mcp into."
  type        = string
  default     = "roshan-baaz-mcp"
}

variable "image" {
  description = "Container image for roshan-baaz-mcp."
  type        = string
  default     = "ghcr.io/roshan-research/roshan-baaz-mcp:latest"
}

variable "replicas" {
  description = "Number of replicas."
  type        = number
  default     = 2
}

variable "default_instance" {
  description = "Name of the instance used when a tool omits 'instance'."
  type        = string
  default     = "default"
}

variable "log_level" {
  description = "Log level for the server."
  type        = string
  default     = "INFO"
}

variable "instances" {
  description = "Map of named Baaz instances to their base_url and (sensitive) token."
  type = map(object({
    base_url = string
    token    = string
  }))
  sensitive = true

  default = {
    default = {
      base_url = "https://baaz.roshan-ai.ir"
      token    = ""
    }
  }
}
