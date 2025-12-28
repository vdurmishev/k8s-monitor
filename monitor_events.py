from kubernetes import client, watch
from utils import load_k8s_config

def monitor_events():
    """Monitors Kubernetes events in real-time."""
    if not load_k8s_config():
        return

    v1 = client.CoreV1Api()
    w = watch.Watch()
    
    print("Monitoring Kubernetes events (Ctrl+C to stop)...")
    try:
        for event in w.stream(v1.list_event_for_all_namespaces):
            event_type = event['type']
            event_obj = event['object']
            print(f"[{event_type}] {event_obj.metadata.namespace}/{event_obj.involved_object.name}: {event_obj.message}")
    except Exception as e:
        print(f"Error during event monitoring: {e}")
    finally:
        w.stop()

if __name__ == '__main__':
    monitor_events()
