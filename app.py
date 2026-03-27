"""
Streamlit dashboard for Dynamic Pricing Calculator.
Real-time visualization of pricing decisions, risks, and agent activity.
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import requests
import logging

from database import PricingDatabase

logger = logging.getLogger(__name__)

# Page config
st.set_page_config(
    page_title="Dynamic Pricing Dashboard",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    .header {
        color: #1f77b4;
        font-size: 2.5em;
        font-weight: bold;
        margin-bottom: 20px;
    }
    .risk-high {
        color: #d62728;
        font-weight: bold;
    }
    .risk-medium {
        color: #ff7f0e;
        font-weight: bold;
    }
    .risk-low {
        color: #2ca02c;
        font-weight: bold;
    }
    .status-approved {
        background-color: #90EE90;
        padding: 5px 10px;
        border-radius: 5px;
        color: white;
    }
    .status-escalated {
        background-color: #FFB347;
        padding: 5px 10px;
        border-radius: 5px;
        color: white;
    }
    .status-rejected {
        background-color: #FF6B6B;
        padding: 5px 10px;
        border-radius: 5px;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

# Initialize database
db = PricingDatabase()

# API base URL (for calling FastAPI endpoints)
API_BASE_URL = "http://localhost:8000"


def get_risk_color(risk_score):
    """Return color based on risk score"""
    if risk_score < 0.33:
        return "🟢"
    elif risk_score < 0.66:
        return "🟡"
    else:
        return "🔴"


def format_status(status):
    """Format status with color"""
    if status == "APPROVED":
        return "✅ APPROVED"
    elif status == "ESCALATED":
        return "⚠️ ESCALATED"
    else:
        return "❌ FAILED"


# ============================================================================
# MAIN PAGE
# ============================================================================

st.markdown('<div class="header">💰 Dynamic Pricing Dashboard</div>', unsafe_allow_html=True)
st.write("Real-time monitoring of AI-powered pricing decisions across products")

# Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Overview", "📈 History", "⚙️ Latest Decisions", "🎛️ Controls", "📦 Products"])

# ============================================================================
# TAB 1: OVERVIEW
# ============================================================================

with tab1:
    col1, col2, col3, col4 = st.columns(4)
    
    stats = db.get_stats()
    
    with col1:
        st.metric(
            label="📍 Total Decisions",
            value=stats['total_decisions'],
            delta="products monitored"
        )
    
    with col2:
        approved = stats['decisions_by_type'].get('APPROVE', 0)
        st.metric(
            label="✅ Approved",
            value=approved,
            delta=f"{(approved/max(stats['total_decisions'], 1)*100):.1f}%" if stats['total_decisions'] > 0 else "0%"
        )
    
    with col3:
        st.metric(
            label="⚠️ Escalated",
            value=stats['decisions_by_type'].get('ESCALATE', 0),
        )
    
    with col4:
        st.metric(
            label="🔴 Risk Score (Avg)",
            value=f"{stats['avg_risk_score']:.2f}",
            delta="📉 Lower is better"
        )
    
    st.divider()
    
    # Charts Row 1
    col1, col2 = st.columns(2)
    
    with col1:
        # Decision Distribution
        decisions_data = stats['decisions_by_type']
        if decisions_data:
            fig = go.Figure(data=[
                go.Pie(
                    labels=list(decisions_data.keys()),
                    values=list(decisions_data.values()),
                    hole=0.3,
                    marker=dict(colors=['#2ca02c', '#ff7f0e', '#d62728'])
                )
            ])
            fig.update_layout(
                title="Decision Distribution",
                height=400,
                showlegend=True
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Risk Score Distribution
        all_decisions = db.get_all_decisions(limit=100)
        if all_decisions:
            risk_scores = [d['risk_score'] for d in all_decisions]
            fig = go.Figure(data=[
                go.Histogram(
                    x=risk_scores,
                    nbinsx=20,
                    marker=dict(color='#1f77b4')
                )
            ])
            fig.update_layout(
                title="Risk Score Distribution",
                xaxis_title="Risk Score",
                yaxis_title="Count",
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)
    
    st.divider()
    
    # Confidence Score Chart
    if all_decisions:
        confidence_scores = [d['price_confidence'] for d in all_decisions]
        fig = go.Figure(data=[
            go.Histogram(
                x=confidence_scores,
                nbinsx=20,
                marker=dict(color='#ff7f0e')
            )
        ])
        fig.update_layout(
            title="Data Confidence Distribution",
            xaxis_title="Confidence Score",
            yaxis_title="Count",
            height=350
        )
        st.plotly_chart(fig, use_container_width=True)


# ============================================================================
# TAB 2: HISTORY
# ============================================================================

with tab2:
    st.subheader("📈 Pricing History")
    
    limit = st.slider("Show last N decisions", min_value=10, max_value=100, value=50)
    
    decisions = db.get_all_decisions(limit=limit)
    
    if decisions:
        # Convert to DataFrame
        df = pd.DataFrame(decisions)
        
        # Format columns
        df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %H:%M:%S')
        df['risk_score'] = df['risk_score'].apply(lambda x: f"{x:.2f}")
        df['price_confidence'] = df['price_confidence'].apply(lambda x: f"{x:.1%}")
        df['final_price'] = df['final_price'].apply(lambda x: f"₹{x:.2f}")
        df['suggested_price'] = df['suggested_price'].apply(lambda x: f"₹{x:.2f}")
        df['cost_price'] = df['cost_price'].apply(lambda x: f"₹{x:.2f}")
        
        # Reorder columns
        df = df[[
            'product_name', 'cost_price', 'suggested_price', 'final_price',
            'status', 'auditor_decision', 'risk_score', 'price_confidence', 'created_at'
        ]]
        
        st.dataframe(df, use_container_width=True, hide_index=True)
        
        st.info(f"📌 Showing {len(df)} recent decisions")
    else:
        st.warning("No pricing decisions found in history")


# ============================================================================
# TAB 3: LATEST DECISIONS
# ============================================================================

with tab3:
    st.subheader("⚙️ Latest Decisions")
    
    all_decisions = db.get_all_decisions(limit=10)
    
    if all_decisions:
        for decision in all_decisions:
            with st.container(border=True):
                col1, col2, col3 = st.columns([2, 2, 1])
                
                with col1:
                    st.write(f"**{decision['product_name']}** (ID: {decision['product_id']})")
                    st.write(f"Cost: ₹{decision['cost_price']:.2f}")
                    st.write(f"Suggested: ₹{decision['suggested_price']:.2f}")
                    st.write(f"Final: ₹{decision['final_price']:.2f}")
                
                with col2:
                    st.write(f"**Status**: {format_status(decision['status'])}")
                    st.write(f"**Decision**: {decision['auditor_decision']}")
                    st.write(f"**Created**: {decision['created_at']}")
                
                with col3:
                    st.write(f"{get_risk_color(decision['risk_score'])} Risk")
                    st.write(f"Risk: {decision['risk_score']:.2f}")
                    st.write(f"Conf: {decision['price_confidence']:.1%}")
    else:
        st.info("No decisions available yet. Run a pricing check to see results.")


# ============================================================================
# TAB 4: CONTROLS
# ============================================================================

with tab4:
    st.subheader("🎛️ System Controls")
    
    # Scheduler Status
    st.write("**📅 Background Scheduler Status**")
    try:
        response = requests.get(f"{API_BASE_URL}/scheduler/status")
        if response.status_code == 200:
            status_data = response.json()
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Status", status_data['status'].upper())
            
            with col2:
                if status_data.get('next_run'):
                    next_run = datetime.fromisoformat(status_data['next_run'])
                    time_until = (next_run - datetime.now()).total_seconds() / 3600
                    st.metric("Next Run", f"{time_until:.1f}h away")
            
            with col3:
                st.metric("Trigger", "Every 2 days")
        else:
            st.error("Could not fetch scheduler status")
    except Exception as e:
        st.warning(f"Could not connect to API: {e}")
    
    st.divider()
    
    # Manual Pricing Check
    st.write("**🔄 Manual Pricing Check**")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        product_name = st.text_input("Product Name", value="Premium Wireless Headphones")
    
    with col2:
        cost_price = st.number_input("Cost Price (₹)", value=5000.0, min_value=0.0)
    
    competitor_urls = st.text_area(
        "Competitor URLs (one per line)",
        value="https://amazon.in/product/headphones-1\nhttps://flipkart.com/product/headphones-2\nhttps://myntra.com/product/headphones-3",
        height=100
    )
    
    if st.button("🚀 Run Pricing Check", use_container_width=True):
        urls = [url.strip() for url in competitor_urls.split('\n') if url.strip()]
        
        try:
            with st.spinner("Running pricing workflow..."):
                response = requests.post(
                    f"{API_BASE_URL}/pricing/calculate",
                    json={
                        "product_id": 1,
                        "product_name": product_name,
                        "cost_price": cost_price,
                        "competitor_urls": urls
                    }
                )
            
            if response.status_code == 200:
                result = response.json()
                st.success("✅ Pricing calculation completed!")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Suggested Price", f"₹{result['suggested_price']:.2f}")
                    st.metric("Status", result['status'])
                
                with col2:
                    st.metric("Final Price", f"₹{result['final_price']:.2f}")
                    st.metric("Decision", result['auditor_decision'])
                
                st.write("---")
                st.write(f"**Risk Score**: {result['risk_score']:.2f}")
                st.write(f"**Confidence**: {result['price_confidence']:.1%}")
            else:
                st.error(f"API Error: {response.text}")
        except Exception as e:
            st.error(f"Connection Error: {e}")
    
    st.divider()
    
    # API Health
    st.write("**🏥 API Health**")
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        if response.status_code == 200:
            health = response.json()
            st.success(f"✅ API is {health['status']}")
        else:
            st.error("API is not responding")
    except Exception as e:
        st.error(f"Could not connect to API: {e}")


# ============================================================================
# TAB 5: PRODUCT MANAGEMENT (DYNAMIC)
# ============================================================================

with tab5:
    st.subheader("📦 Manage Monitored Products")
    st.write("Add, remove, or update products for automatic pricing monitoring.")
    
    # Get current products
    try:
        response = requests.get(f"{API_BASE_URL}/products/all")
        if response.status_code == 200:
            all_products_data = response.json()
            all_products = all_products_data.get('products', [])
            
            # Display current products
            st.write("**Current Monitored Products:**")
            if all_products:
                for product in all_products:
                    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
                    
                    with col1:
                        st.write(f"**{product['product_name']}** (ID: {product.get('product_id')})")
                        st.write(f"Cost: ₹{product['cost_price']:.2f}")
                    
                    with col2:
                        status = "✅ Enabled" if product.get('enabled', True) else "❌ Disabled"
                        st.write(status)
                    
                    with col3:
                        urls_count = len(product.get('competitor_urls', []))
                        st.write(f"📍 {urls_count} URLs")
                    
                    with col4:
                        if st.button(f"🗑️ Delete", key=f"delete_{product['product_id']}"):
                            del_response = requests.delete(f"{API_BASE_URL}/products/{product['product_id']}")
                            if del_response.status_code == 200:
                                st.success(f"Deleted {product['product_name']}")
                                st.rerun()
                            else:
                                st.error(f"Failed to delete product")
            else:
                st.info("No products configured yet.")
        else:
            st.error("Could not fetch products")
    except Exception as e:
        st.error(f"Connection Error: {e}")
    
    st.divider()
    
    # Add new product
    st.write("**➕ Add New Product**")
    
    col1, col2 = st.columns(2)
    
    with col1:
        new_product_id = st.number_input("Product ID", min_value=1, value=3)
        new_product_name = st.text_input("Product Name", value="New Product")
        new_cost_price = st.number_input("Cost Price (₹)", min_value=0.0, value=1000.0)
    
    with col2:
        st.write("**Competitor URLs**")
        url1 = st.text_input("URL 1", value="https://amazon.in/...")
        url2 = st.text_input("URL 2", value="https://flipkart.com/...")
        url3 = st.text_input("URL 3", value="")
    
    # Collect URLs
    urls = [url.strip() for url in [url1, url2, url3] if url.strip()]
    
    if st.button("✅ Add Product", use_container_width=True):
        if not urls:
            st.error("Add at least one competitor URL")
        else:
            try:
                response = requests.post(
                    f"{API_BASE_URL}/products/add",
                    json={
                        "product_id": new_product_id,
                        "product_name": new_product_name,
                        "cost_price": new_cost_price,
                        "competitor_urls": urls
                    }
                )
                
                if response.status_code == 200:
                    st.success(f"✅ Product '{new_product_name}' added successfully!")
                    st.rerun()
                else:
                    st.error(f"Error: {response.json().get('detail', 'Failed to add product')}")
            except Exception as e:
                st.error(f"Connection Error: {e}")
    
    st.divider()
    
    # Edit product
    st.write("**✏️ Update Product**")
    
    try:
        response = requests.get(f"{API_BASE_URL}/products/all")
        if response.status_code == 200:
            all_products = response.json().get('products', [])
            
            if all_products:
                selected_product = st.selectbox(
                    "Select product to update",
                    options=all_products,
                    format_func=lambda x: f"{x['product_name']} (ID: {x['product_id']})"
                )
                
                col1, col2 = st.columns(2)
                
                with col1:
                    update_name = st.text_input("Product Name", value=selected_product['product_name'])
                    update_cost = st.number_input("Cost Price (₹)", value=selected_product['cost_price'], min_value=0.0)
                
                with col2:
                    st.write("**Competitor URLs**")
                    existing_urls = selected_product.get('competitor_urls', [])
                    update_url1 = st.text_input("URL 1", value=existing_urls[0] if len(existing_urls) > 0 else "")
                    update_url2 = st.text_input("URL 2", value=existing_urls[1] if len(existing_urls) > 1 else "")
                    update_url3 = st.text_input("URL 3", value=existing_urls[2] if len(existing_urls) > 2 else "")
                
                update_urls = [url.strip() for url in [update_url1, update_url2, update_url3] if url.strip()]
                
                if st.button("💾 Update Product", use_container_width=True):
                    if not update_urls:
                        st.error("Add at least one competitor URL")
                    else:
                        try:
                            response = requests.put(
                                f"{API_BASE_URL}/products/{selected_product['product_id']}",
                                json={
                                    "product_id": selected_product['product_id'],
                                    "product_name": update_name,
                                    "cost_price": update_cost,
                                    "competitor_urls": update_urls
                                }
                            )
                            
                            if response.status_code == 200:
                                st.success(f"✅ Product updated successfully!")
                                st.rerun()
                            else:
                                st.error(f"Error: {response.json().get('detail', 'Failed to update')}")
                        except Exception as e:
                            st.error(f"Connection Error: {e}")
            else:
                st.info("No products to update")
    except Exception as e:
        st.warning(f"Could not fetch products: {e}")


# ============================================================================
# FOOTER
# ============================================================================

st.divider()
st.markdown(
    """
    **Dynamic Pricing Calculator** | AI-Powered Pricing Agent
    
    - 📊 Real-time pricing decisions
    - 🤖 LLM-based audit and approval
    - ⚡ Concurrent scraping and analysis
    - 📈 Full decision history and analytics
    """
)
