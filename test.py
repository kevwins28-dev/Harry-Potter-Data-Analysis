import streamlit as st
import pandas as pd
import plotly.express as px
import os

# --- 1. DATA LOADING AND CLEANING ---

# List of all expected numerical score columns
NUMERICAL_COLS = ['Bravery', 'Intelligence', 'Loyalty', 'Ambition', 
                  'Dark Arts Knowledge', 'Quidditch Skills', 
                  'Dueling Skills', 'Creativity']

# Correct filename based on our last interaction
FILE_NAME = 'harry_potter_1000_students.csv'

@st.cache_data
def load_and_clean_data(file_name=FILE_NAME):
    """Loads, cleans, and prepares the Harry Potter data."""
    
    # --- Load Data Safely ---
    try:
        df = pd.read_csv(file_name)
    except FileNotFoundError:
        st.error(f"Error: Dataset '{file_name}' not found. Please ensure the CSV is in the same folder.")
        return pd.DataFrame({'House': ['Error'], 'Count': [0]}) 

    # --- Check for Essential Columns ---
    if 'House' not in df.columns:
        st.error("KeyError: Column 'House' not found in your CSV. Please check the header name.")
        return pd.DataFrame({'House': ['Error'], 'Count': [0]})

    # 1. Standardize Categorical Data
    df['House'] = df['House'].astype(str).str.title()
    if 'Blood Status' in df.columns:
        df['Blood Status'] = df['Blood Status'].astype(str).str.title().fillna('Unknown')
    
    # 2. Handle Missing Numerical Data: Fill with the median score
    for col in NUMERICAL_COLS:
        if col in df.columns:
            # Coerce to numeric, fill NaN with median
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(df[col].median())
    
    # 3. Feature Engineering
    if all(col in df.columns for col in ['Dueling Skills', 'Dark Arts Knowledge']):
        df['Combat_Score'] = df['Dueling Skills'] + df['Dark Arts Knowledge']
    else:
        df['Combat_Score'] = 0 

    return df

# Load the cleaned data once
df = load_and_clean_data()

# Exit gracefully if data loading failed or a critical column is missing
if 'Error' in df['House'].unique():
    st.stop()


# --- 2. CHART GENERATION FUNCTIONS ---

def get_character_count_chart(data):
    """Chart 1: Count of Characters per House (Bar Chart)"""
    house_counts = data['House'].value_counts().reset_index()
    house_counts.columns = ['House', 'Count']
    fig = px.bar(house_counts, x='House', y='Count', 
                 title='1. Character Count by Hogwarts House',
                 color='House', template='plotly_dark')
    return fig

def get_blood_status_chart(data):
    """Chart 2: Blood Status Proportions (Doughnut Chart)"""
    if 'Blood Status' not in data.columns:
        return px.bar(title='2. Blood Status Data Missing')
        
    blood_counts = data['Blood Status'].value_counts().reset_index()
    blood_counts.columns = ['Blood Status', 'Count']
    fig = px.pie(blood_counts, values='Count', names='Blood Status', 
                 title='2. Character Blood Status Breakdown', hole=0.5)
    return fig

def get_bravery_ambition_chart(data):
    """Chart 3: Scatter Plot - Bravery vs. Ambition (House Conflict Axis)"""
    if 'Bravery' not in data.columns or 'Ambition' not in data.columns:
        return px.bar(title='3. Bravery/Ambition Data Missing')
        
    hover_cols = ['House', 'Blood Status'] if 'Blood Status' in data.columns else ['House']
    fig = px.scatter(data, x='Bravery', y='Ambition', color='House', 
                     hover_data=hover_cols,
                     title='3. Bravery vs. Ambition (Slytherin-Gryffindor Axis)',
                     template='plotly_white')
    return fig

def get_loyalty_distribution_chart(data):
    """Chart 4: Box Plot - Loyalty Distribution by House"""
    if 'Loyalty' not in data.columns:
        return px.bar(title='4. Loyalty Data Missing')
        
    fig = px.box(data, x='House', y='Loyalty', color='House',
                 title='4. Loyalty Score Distribution by House')
    return fig

def get_dark_arts_comparison_chart(data):
    """Chart 5: Average Dark Arts Knowledge by House (Bar Chart)"""
    if 'Dark Arts Knowledge' not in data.columns:
        return px.bar(title='5. Dark Arts Data Missing')
        
    avg_dark_arts = data.groupby('House')['Dark Arts Knowledge'].mean().reset_index()
    fig = px.bar(avg_dark_arts, x='House', y='Dark Arts Knowledge', 
                 title='5. Average Dark Arts Knowledge by House',
                 color='Dark Arts Knowledge', color_continuous_scale=px.colors.sequential.Inferno)
    return fig


# --- 3. STREAMLIT UI LAYOUT ---

st.set_page_config(layout="wide")
st.title("🧙 Harry Potter Trait Analyzer ⚡")
st.markdown("### College Mini Project: Character Traits, House Analysis, and Statistical Distribution")

# Create two columns for the dashboard layout
col1, col2 = st.columns(2)

# --- COLUMN 1 CHARTS ---
with col1:
    st.plotly_chart(get_character_count_chart(df), use_container_width=True)
    st.plotly_chart(get_bravery_ambition_chart(df), use_container_width=True)
    st.plotly_chart(get_loyalty_distribution_chart(df), use_container_width=True)

# --- COLUMN 2 CHARTS & METRICS ---
with col2:
    st.plotly_chart(get_blood_status_chart(df), use_container_width=True)
    st.plotly_chart(get_dark_arts_comparison_chart(df), use_container_width=True)
    
    st.subheader("Interactive Trait Metrics")
    
    # Select Box / Widget
    if len(df['House'].unique()) > 1:
        selected_house = st.selectbox(
            'Select a House to Analyze:',
            df['House'].unique()
        )
    else:
        selected_house = df['House'].iloc[0] if not df.empty else "N/A"
        st.info(f"Analyzing only one house: {selected_house}")

    # Filter data based on selection
    filtered_df = df[df['House'] == selected_house]
    
    # Calculate key metrics (only if columns exist)
    avg_int = filtered_df['Intelligence'].mean() if 'Intelligence' in filtered_df.columns else 0
    avg_comb = filtered_df['Combat_Score'].mean() if 'Combat_Score' in filtered_df.columns else 0
    
    st.metric(label=f"Average Intelligence ({selected_house})", 
              value=f"{avg_int:.2f}", 
              delta=f"{avg_comb:.2f} Avg. Combat Score")