import os
import yaml
from kubernetes import config, client, utils

def load_k8s_config():
    """Loads Kubernetes configuration, supporting both local and in-cluster."""
    try:
        if "KUBERNETES_SERVICE_HOST" in os.environ:
            config.load_incluster_config()
            print("Loaded in-cluster config")
        else:
            config.load_kube_config()
            print("Loaded local kube-config")
        return True
    except Exception as e:
        print(f"Failed to load K8s config: {e}")
        return False

def deploy_from_yaml(yaml_content):
    """Deploys Kubernetes resources from a YAML string."""
    if not load_k8s_config():
        return False, "Failed to load Kubernetes configuration."
    
    try:
        k8s_client = client.ApiClient()
        # Parse YAML to handle multiple documents if needed
        yaml_objects = list(yaml.safe_load_all(yaml_content))
        
        deployed_names = []
        for obj in yaml_objects:
            if obj:
                utils.create_from_dict(k8s_client, obj)
                kind = obj.get("kind", "Object")
                name = obj.get("metadata", {}).get("name", "unnamed")
                deployed_names.append(f"{kind} '{name}'")
        
        if not deployed_names:
            return False, "No valid Kubernetes objects found in YAML."
            
        return True, f"Successfully deployed: {', '.join(deployed_names)}"
    except Exception as e:
        return False, f"Deployment failed: {str(e)}"

def get_cluster_info():
    """Returns basic information about the current Kubernetes cluster."""
    if not load_k8s_config():
        return None
    try:
        v1 = client.VersionApi()
        version = v1.get_code()
        
        # Get current context name
        contexts, active_context = config.list_kube_config_contexts()
        context_name = active_context.get('name', 'N/A')
        
        return {
            "Version": f"{version.major}.{version.minor}",
            "Platform": version.platform,
            "Context": context_name
        }
    except Exception as e:
        print(f"Error getting cluster info: {e}")
        return None
