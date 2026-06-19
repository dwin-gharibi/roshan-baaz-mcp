output "namespace" {
  description = "Namespace roshan-baaz-mcp is deployed into."
  value       = kubernetes_namespace.this.metadata[0].name
}

output "service_name" {
  description = "ClusterIP Service name for roshan-baaz-mcp."
  value       = kubernetes_service.this.metadata[0].name
}

output "instance_names" {
  description = "Names of the configured Baaz instances (no tokens)."
  value       = keys(var.instances)
}

output "deployment_name" {
  description = "Deployment name."
  value       = kubernetes_deployment.this.metadata[0].name
}
