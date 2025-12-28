# This is a sample Python script.

# Press ⌃R to execute it or replace it with your code.
# Press Double ⇧ to search everywhere for classes, files, tool windows, actions, and settings.


from kubernetes import client
from kubernetes.client.rest import ApiException
from utils import load_k8s_config

def list_pods():
    """Lists pods in all namespaces."""
    if not load_k8s_config():
        return
    
    try:
        v1 = client.CoreV1Api()
        print("Listing pods with their IPs:")
        ret = v1.list_pod_for_all_namespaces(watch=False)
        for i in ret.items:
            print(f"{i.status.pod_ip}\t{i.metadata.namespace}\t{i.metadata.name}")
    except ApiException as e:
        print(f"Exception when calling CoreV1Api->list_pod_for_all_namespaces: {e}")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == '__main__':
    list_pods()

# See PyCharm help at https://www.jetbrains.com/help/pycharm/
