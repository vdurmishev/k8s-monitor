import streamlit as st
import pandas as pd
from kubernetes import client, watch
from utils import load_k8s_config, deploy_from_yaml, get_cluster_info
import threading
import queue
import time

st.set_page_config(page_title="K8s Monitor", layout="wide", page_icon="☸️")

# Custom CSS for modern look
st.markdown("""
    <style>
    .main {
        background-color: #f8f9fa;
    }
    .stMetric {
        background-color: #ffffff;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: #ffffff;
        border-radius: 5px 5px 0px 0px;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
    }
    </style>
    """, unsafe_allow_html=True)

st.title("☸️ Kubernetes Monitor")

if 'events' not in st.session_state:
    st.session_state.events = []

@st.cache_data(ttl=10)
def get_pods():
    try:
        if not load_k8s_config():
            return []
        v1 = client.CoreV1Api()
        ret = v1.list_pod_for_all_namespaces(watch=False)
        pod_list = []
        for i in ret.items:
            pod_list.append({
                "Namespace": i.metadata.namespace,
                "Name": i.metadata.name,
                "IP": i.status.pod_ip,
                "Status": i.status.phase,
                "Node": i.spec.node_name
            })
        return pod_list
    except Exception as e:
        st.error(f"Error fetching pods: {e}")
        return []

def monitor_events_thread(q):
    if not load_k8s_config():
        return
    v1 = client.CoreV1Api()
    w = watch.Watch()
    try:
        for event in w.stream(v1.list_event_for_all_namespaces, timeout_seconds=10):
            event_type = event['type']
            event_obj = event['object']
            q.put({
                "Type": event_type,
                "Namespace": event_obj.metadata.namespace,
                "Object": event_obj.involved_object.name,
                "Message": event_obj.message,
                "Time": time.strftime("%H:%M:%S")
            })
    except Exception as e:
        q.put({"Error": str(e)})
    finally:
        w.stop()

# Sidebar for actions
st.sidebar.header("🛠️ Control Panel")

if st.sidebar.button("🔄 Refresh Data", use_container_width=True):
    st.cache_data.clear()

st.sidebar.divider()

st.sidebar.header("🌐 Cluster Info")
cluster_info = get_cluster_info()
if cluster_info:
    st.sidebar.text(f"Context: {cluster_info['Context']}")
    st.sidebar.text(f"K8s Version: {cluster_info['Version']}")
    st.sidebar.text(f"Platform: {cluster_info['Platform']}")
else:
    st.sidebar.warning("Could not retrieve cluster info")

# Metrics Summary
pods = get_pods()
if pods:
    df_pods = pd.DataFrame(pods)
    total_pods = len(df_pods)
    running_pods = len(df_pods[df_pods['Status'] == 'Running'])
    pending_pods = len(df_pods[df_pods['Status'] == 'Pending'])
    failed_pods = len(df_pods[df_pods['Status'].isin(['Failed', 'Unknown'])])

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Pods", total_pods)
    m2.metric("Running", running_pods, delta=f"{running_pods/total_pods:.0%}" if total_pods > 0 else None)
    m3.metric("Pending", pending_pods, delta=f"-{pending_pods}" if pending_pods > 0 else None, delta_color="inverse")
    m4.metric("Failed/Unknown", failed_pods, delta=f"-{failed_pods}" if failed_pods > 0 else None, delta_color="inverse")

st.divider()

# Tabs for Main Content
tab_pods, tab_events, tab_deploy = st.tabs(["📦 Pod Explorer", "🔔 Live Events", "🚀 Quick Deploy"])

with tab_pods:
    st.subheader("Pod Status Overview")
    if pods:
        # Search/Filter capability
        search_query = st.text_input("🔍 Filter pods by name or namespace", "")
        if search_query:
            df_filtered = df_pods[df_pods['Name'].str.contains(search_query, case=False) | 
                                 df_pods['Namespace'].str.contains(search_query, case=False)]
        else:
            df_filtered = df_pods
        
        # Enhanced dataframe with column config
        st.dataframe(
            df_filtered, 
            use_container_width=True, 
            hide_index=True,
            column_config={
                "Status": st.column_config.SelectboxColumn(
                    "Status",
                    help="Current phase of the pod",
                    options=["Running", "Pending", "Failed", "Succeeded", "Unknown", "CrashLoopBackOff", "Terminating"],
                    required=True,
                ),
                "IP": st.column_config.TextColumn("Pod IP"),
                "Name": st.column_config.TextColumn("Pod Name", width="medium"),
            }
        )
    else:
        st.warning("No pods found or failed to load config.")

with tab_events:
    col_e1, col_e2 = st.columns([3, 1])
    with col_e1:
        st.subheader("Recent Cluster Events")
    with col_e2:
        poll_btn = st.button("📡 Poll for Events", use_container_width=True)
    
    if poll_btn:
        event_queue = queue.Queue()
        t = threading.Thread(target=monitor_events_thread, args=(event_queue,))
        t.start()
        with st.spinner("Fetching events..."):
            t.join(timeout=3)
        
        new_events = []
        while not event_queue.empty():
            item = event_queue.get()
            if "Error" in item:
                st.error(f"Event monitoring error: {item['Error']}")
            else:
                new_events.insert(0, item)
        
        if new_events:
            st.session_state.events = (new_events + st.session_state.events)[:50]
            st.success(f"Fetched {len(new_events)} new events")

    if st.session_state.events:
        df_events = pd.DataFrame(st.session_state.events)
        st.dataframe(df_events, use_container_width=True, hide_index=True)
    else:
        st.info("No events captured yet. Click 'Poll for Events' to refresh.")

with tab_deploy:
    st.subheader("Deploy Resource from YAML")
    col_d1, col_d2 = st.columns([2, 1])
    
    with col_d1:
        yaml_input = st.text_area("YAML Configuration", height=300, 
                                 placeholder="apiVersion: v1\nkind: Pod\nmetadata:\n  name: my-pod\nspec:\n  containers:\n  - name: nginx\n    image: nginx")
    
    with col_d2:
        st.markdown("""
        ### Instructions
        1. Paste your K8s YAML (Pod, Service, etc.)
        2. Click **Deploy**
        3. Check the Pod Explorer tab
        """)
        if st.button("🚀 Deploy to Cluster", use_container_width=True):
            if yaml_input.strip():
                with st.spinner("Processing deployment..."):
                    success, message = deploy_from_yaml(yaml_input)
                    if success:
                        st.success(message)
                        st.cache_data.clear()
                    else:
                        st.error(message)
            else:
                st.warning("Please enter YAML content.")

st.sidebar.info("Kubernetes Monitor v1.1")
