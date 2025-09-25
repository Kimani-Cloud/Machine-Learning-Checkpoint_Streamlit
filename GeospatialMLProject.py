
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.metrics import classification_report, confusion_matrix, mean_squared_error, r2_score, accuracy_score
from sklearn.cluster import KMeans
import folium
from streamlit_folium import st_folium
from geopy.geocoders import Nominatim
import warnings
warnings.filterwarnings('ignore')

# Set page configuration
st.set_page_config(
    page_title="Geospatial ML Project",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #4a9eff;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: bold;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
    }
    .section-header {
        font-size: 2rem;
        color: #64b5f6;
        margin-top: 2rem;
        margin-bottom: 1rem;
        font-weight: bold;
    }
    .highlight {
        background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%);
        color: #ecf0f1;
        padding: 2rem;
        border-radius: 15px;
        margin: 1rem 0;
        border: 2px solid #3498db;
        box-shadow: 0 8px 25px rgba(0,0,0,0.3);
    }
    .highlight h3 {
        color: #74b9ff !important;
        margin-top: 0;
        font-weight: bold;
        font-size: 1.5rem;
    }
    .highlight p {
        color: #ddd !important;
        font-size: 1.1rem;
        line-height: 1.6;
        margin-bottom: 0;
    }
    .stApp {
        background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%);
        color: #ecf0f1;
    }
    .css-1d391kg {
        background: rgba(44, 62, 80, 0.8);
        backdrop-filter: blur(10px);
        border-radius: 15px;
        padding: 1rem;
    }
    /* Override Streamlit's default text colors */
    .stMarkdown, .stText, p, div {
        color: #ecf0f1 !important;
    }
    .stMetric {
        background: rgba(52, 73, 94, 0.8);
        padding: 1rem;
        border-radius: 10px;
        border: 1px solid #3498db;
    }
    .stInfo {
        background: rgba(52, 152, 219, 0.2);
        border-left: 4px solid #3498db;
    }
</style>
""", unsafe_allow_html=True)

class GeospatialMLProject:
    def __init__(self):
        self.df = None
        self.dataset_choice = None
        self.target_variable = None
        self.model = None
        self.scaler = StandardScaler()
        
    def load_dataset(self):
        try:
            self.df = pd.read_csv('AB_NYC_2019.csv')
            # Fix data types to avoid Arrow conversion issues
            for col in self.df.columns:
                if self.df[col].dtype == 'object':
                    try:
                        # Try to convert to numeric first
                        pd.to_numeric(self.df[col], errors='raise')
                    except:
                        # If not numeric, ensure it's proper string type
                        self.df[col] = self.df[col].astype('string')
            st.success("✅ Dataset loaded successfully from Airbnb NYC listings!")
            return True
        except:
            # Fallback: Create synthetic geospatial dataset
            st.warning("⚠️ Couldn't load remote dataset. Using synthetic geospatial data...")
            self.create_synthetic_geospatial_data()
            return True
    
    def create_synthetic_geospatial_data(self):
        """Create synthetic geospatial dataset for demonstration"""
        np.random.seed(42)
        n_samples = 1000
        
        # Synthetic NYC-like coordinates
        nyc_lat_range = (40.70, 40.80)  # Manhattan latitude range
        nyc_lon_range = (-74.02, -73.90)  # Manhattan longitude range
        
        data = {
            'latitude': np.random.uniform(nyc_lat_range[0], nyc_lat_range[1], n_samples),
            'longitude': np.random.uniform(nyc_lon_range[0], nyc_lon_range[1], n_samples),
            'price': np.random.normal(150, 50, n_samples).clip(50, 500),
            'bedrooms': np.random.choice([1, 2, 3, 4], n_samples, p=[0.4, 0.3, 0.2, 0.1]),
            'bathrooms': np.random.choice([1, 1.5, 2, 2.5], n_samples, p=[0.5, 0.3, 0.15, 0.05]),
            'square_feet': np.random.normal(800, 200, n_samples).clip(400, 1500),
            'neighborhood': np.random.choice(['Manhattan', 'Brooklyn', 'Queens', 'Bronx'], n_samples),
            'distance_to_subway': np.random.exponential(0.2, n_samples).clip(0.01, 1.0),
            'crime_rate': np.random.uniform(0.1, 10.0, n_samples),
            'rating': np.random.uniform(3.0, 5.0, n_samples)
        }
        
        self.df = pd.DataFrame(data)
        
        # Convert data types to ensure compatibility with Streamlit
        self.df['bedrooms'] = self.df['bedrooms'].astype('int32')
        self.df['price'] = self.df['price'].astype('float32')
        self.df['square_feet'] = self.df['square_feet'].astype('float32')
        self.df['bathrooms'] = self.df['bathrooms'].astype('float32')
        self.df['distance_to_subway'] = self.df['distance_to_subway'].astype('float32')
        self.df['crime_rate'] = self.df['crime_rate'].astype('float32')
        self.df['rating'] = self.df['rating'].astype('float32')
        self.df['latitude'] = self.df['latitude'].astype('float32')
        self.df['longitude'] = self.df['longitude'].astype('float32')
        self.df['neighborhood'] = self.df['neighborhood'].astype(str)
        
        # Create target variable (price category)
        price_quantiles = self.df['price'].quantile([0.33, 0.66])
        self.df['price_category'] = pd.cut(self.df['price'], 
                                         bins=[0, price_quantiles[0.33], price_quantiles[0.66], float('inf')],
                                         labels=['Low', 'Medium', 'High'])
        
        st.info("📊 Synthetic geospatial dataset created with 1000 property listings in NYC area")

    def data_preprocessing(self):
        """Handle data preprocessing"""
        st.subheader("🔧 Data Preprocessing")
        
        # Ensure dataset is loaded
        if self.df is None:
            st.warning("Dataset not loaded. Loading now...")
            self.load_dataset()
        
        # Double-check that self.df is not None after loading
        if self.df is None:
            st.error("Failed to load dataset. Cannot preprocess data.")
            return None
        
        # Display missing values
        if self.df.isnull().sum().sum() > 0:
            st.write("### Missing Values Before Processing:")
            st.write(self.df.isnull().sum())
            
            # Handle missing values
            numeric_cols = self.df.select_dtypes(include=[np.number]).columns
            categorical_cols = self.df.select_dtypes(include=['object']).columns
            
            for col in numeric_cols:
                if self.df[col].isnull().sum() > 0:
                    self.df[col].fillna(self.df[col].median(), inplace=True)
            
            for col in categorical_cols:
                if self.df[col].isnull().sum() > 0:
                    self.df[col].fillna(self.df[col].mode()[0], inplace=True)
            
            st.write("### Missing Values After Processing:")
            st.write(self.df.isnull().sum())
        else:
            st.success("✅ No missing values found!")
        
        # Remove duplicates
        initial_shape = self.df.shape[0]
        self.df = self.df.drop_duplicates()
        final_shape = self.df.shape[0]
        
        if initial_shape != final_shape:
            st.info(f"🧹 Removed {initial_shape - final_shape} duplicate rows")
        
        return self.df

    def feature_engineering(self):
        """Perform feature engineering"""
        st.subheader("⚙️ Feature Engineering")
        
        # Create new features based on geospatial data
        if self.df is not None and all(col in self.df.columns for col in ['latitude', 'longitude']):
            # Calculate distance from city center (Times Square)
            times_square_lat, times_square_lon = 40.7580, -73.9855
            
            # Haversine distance calculation
            def haversine_distance(lat1, lon1, lat2, lon2):
                R = 6371  # Earth radius in km
                dlat = np.radians(lat2 - lat1)
                dlon = np.radians(lon2 - lon1)
                a = np.sin(dlat/2)**2 + np.cos(np.radians(lat1)) * np.cos(np.radians(lat2)) * np.sin(dlon/2)**2
                c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
                return R * c
            
            self.df['distance_from_center'] = self.df.apply(
                lambda row: haversine_distance(row['latitude'], row['longitude'], 
                                             times_square_lat, times_square_lon), axis=1
            )
            
            # Create borough feature based on coordinates
            def get_borough(lat, lon):
                if 40.70 <= lat <= 40.88 and -74.02 <= lon <= -73.90:
                    return 'Manhattan'
                elif 40.56 <= lat <= 40.74 and -74.06 <= lon <= -73.82:
                    return 'Brooklyn'
                elif 40.68 <= lat <= 40.81 and -73.96 <= lon <= -73.70:
                    return 'Queens'
                elif 40.78 <= lat <= 40.92 and -73.93 <= lon <= -73.75:
                    return 'Bronx'
                else:
                    return 'Other'
            
            self.df['borough'] = self.df.apply(lambda row: get_borough(row['latitude'], row['longitude']), axis=1)
            
            st.success("✅ Created new geospatial features: distance_from_center and borough")

        # Create interaction features
        if all(col in self.df.columns for col in ['bedrooms', 'bathrooms']):
            if self.df['bedrooms'] is not None and self.df['bathrooms'] is not None:
                self.df['bed_bath_ratio'] = self.df['bedrooms'] / self.df['bathrooms']
                self.df['bed_bath_ratio'].replace([np.inf, -np.inf], 0, inplace=True)
                self.df['bed_bath_ratio'].fillna(0, inplace=True)
        
        if all(col in self.df.columns for col in ['square_feet', 'bedrooms']):
            self.df['sqft_per_bedroom'] = self.df['square_feet'] / self.df['bedrooms']
            self.df['sqft_per_bedroom'].replace([np.inf, -np.inf], 0, inplace=True)
        
        st.write("### Engineered Features Sample:")
        st.dataframe(self.df.select_dtypes(include=[np.number]).iloc[:, -5:].head())
        
        return self.df

    def exploratory_data_analysis(self):
        """Perform exploratory data analysis with visualizations"""
        st.subheader("📊 Exploratory Data Analysis")
        
        # Basic statistics
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("### Dataset Overview")
            st.write(f"**Shape:** {self.df.shape}")
            st.write(f"**Columns:** {len(self.df.columns)}")
            st.write(f"**Numeric columns:** {len(self.df.select_dtypes(include=[np.number]).columns)}")
            st.write(f"**Categorical columns:** {len(self.df.select_dtypes(include=['object']).columns)}")
        
        with col2:
            st.write("### Basic Statistics")
            st.dataframe(self.df.describe())
        
        # Geospatial visualization
        st.write("### Geospatial Distribution")
        
        if all(col in self.df.columns for col in ['latitude', 'longitude']):
            # Create interactive map
            fig = px.scatter_mapbox(
                self.df.head(200),  # Limit for performance
                lat="latitude",
                lon="longitude",
                color="price" if 'price' in self.df.columns else self.df.columns[2],
                size="square_feet" if 'square_feet' in self.df.columns else None,
                hover_data=self.df.columns.tolist(),
                zoom=10,
                height=400,
                title="Property Distribution Map"
            )
            fig.update_layout(mapbox_style="open-street-map")
            st.plotly_chart(fig, use_container_width=True)
        
        # Distribution plots
        st.write("### Feature Distributions")
        
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            selected_feature = st.selectbox("Select feature for distribution plot:", numeric_cols)
            
            col1, col2 = st.columns(2)
            with col1:
                fig_hist = px.histogram(self.df, x=selected_feature, title=f"Distribution of {selected_feature}")
                st.plotly_chart(fig_hist, use_container_width=True)
            
            with col2:
                fig_box = px.box(self.df, y=selected_feature, title=f"Box Plot of {selected_feature}")
                st.plotly_chart(fig_box, use_container_width=True)
        
        # Correlation heatmap
        st.write("### Correlation Heatmap")
        if len(numeric_cols) > 1:
            corr_matrix = self.df[numeric_cols].corr()
            fig_corr = px.imshow(corr_matrix, 
                               title="Feature Correlation Matrix",
                               aspect="auto")
            st.plotly_chart(fig_corr, use_container_width=True)

    def model_training(self):
        """Train machine learning models"""
        st.subheader("🤖 Model Training")
        
        # Problem type selection
        problem_type = st.radio("Select Problem Type:", 
                               ["Classification", "Regression"], 
                               help="Choose based on your target variable type")
        
        # Target variable selection
        available_targets = self.df.select_dtypes(include=[np.number]).columns
        if problem_type == "Classification":
            # Look for categorical targets or create from numeric
            categorical_targets = self.df.select_dtypes(include=['object', 'category']).columns
            if len(categorical_targets) > 0:
                available_targets = list(available_targets) + list(categorical_targets)
        
        self.target_variable = st.selectbox("Select Target Variable:", available_targets)
        
        # Feature selection
        available_features = [col for col in self.df.columns if col != self.target_variable]
        selected_features = st.multiselect("Select Features for Modeling:", 
                                         available_features,
                                         default=available_features[:min(5, len(available_features))])
        
        if not selected_features:
            st.error("Please select at least one feature for modeling")
            return
        
        # Prepare data
        X = self.df[selected_features]
        y = self.df[self.target_variable]
        
        # Handle categorical variables
        categorical_cols = X.select_dtypes(include=['object']).columns
        if len(categorical_cols) > 0:
            X_encoded = pd.get_dummies(X, columns=categorical_cols, drop_first=True)
        else:
            X_encoded = X.copy()
        
        # Handle missing values in features
        X_encoded = X_encoded.fillna(X_encoded.mean())
        
        # Split data
        test_size = st.slider("Test Set Size:", 0.1, 0.4, 0.2)
        X_train, X_test, y_train, y_test = train_test_split(X_encoded, y, test_size=test_size, random_state=42)
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Model selection
        if problem_type == "Classification":
            model_choice = st.selectbox("Select Classification Model:", 
                                      ["Random Forest", "Logistic Regression"])
            
            if model_choice == "Random Forest":
                model = RandomForestClassifier(n_estimators=100, random_state=42)
            else:
                model = LogisticRegression(random_state=42)
                
        else:  # Regression
            model_choice = st.selectbox("Select Regression Model:", 
                                      ["Random Forest", "Linear Regression"])
            
            if model_choice == "Random Forest":
                model = RandomForestRegressor(n_estimators=100, random_state=42)
            else:
                model = LinearRegression()
        
        # Train model
        if st.button("🚀 Train Model"):
            with st.spinner("Training model..."):
                model.fit(X_train_scaled, y_train)
                self.model = model
                
                # Predictions
                y_pred = model.predict(X_test_scaled)
                y_pred_proba = model.predict_proba(X_test_scaled)[:, 1] if problem_type == "Classification" else None
                
                # Evaluation
                st.write("### Model Performance")
                
                if problem_type == "Classification":
                    accuracy = accuracy_score(y_test, y_pred)
                    st.metric("Accuracy", f"{accuracy:.3f}")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write("**Classification Report:**")
                        st.text(classification_report(y_test, y_pred))
                    
                    with col2:
                        st.write("**Confusion Matrix:**")
                        cm = confusion_matrix(y_test, y_pred)
                        fig_cm = px.imshow(cm, text_auto=True, title="Confusion Matrix")
                        st.plotly_chart(fig_cm, use_container_width=True)
                
                else:  # Regression
                    mse = mean_squared_error(y_test, y_pred)
                    r2 = r2_score(y_test, y_pred)
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric("Mean Squared Error", f"{mse:.3f}")
                    with col2:
                        st.metric("R² Score", f"{r2:.3f}")
                    
                    # Regression plot
                    fig_reg = px.scatter(x=y_test, y=y_pred, 
                                       labels={'x': 'Actual', 'y': 'Predicted'},
                                       title="Actual vs Predicted Values")
                    fig_reg.add_shape(type='line', x0=y_test.min(), y0=y_test.min(), 
                                    x1=y_test.max(), y1=y_test.max())
                    st.plotly_chart(fig_reg, use_container_width=True)
                
                # Feature importance
                if hasattr(model, 'feature_importances_'):
                    st.write("### Feature Importance")
                    feature_importance = pd.DataFrame({
                        'feature': X_encoded.columns,
                        'importance': model.feature_importances_
                    }).sort_values('importance', ascending=False)
                    
                    fig_importance = px.bar(feature_importance.head(10), 
                                          x='importance', y='feature',
                                          title="Top 10 Most Important Features")
                    st.plotly_chart(fig_importance, use_container_width=True)

    def clustering_analysis(self):
        """Perform clustering analysis"""
        st.subheader("🔍 Clustering Analysis")
        
        # Feature selection for clustering
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns
        clustering_features = st.multiselect("Select features for clustering:", 
                                           numeric_cols,
                                           default=numeric_cols[:min(3, len(numeric_cols))])
        
        if len(clustering_features) < 2:
            st.warning("Please select at least 2 features for clustering")
            return
        
        X_cluster = self.df[clustering_features].fillna(self.df[clustering_features].mean())
        
        # Determine optimal k using elbow method
        st.write("### Determine Optimal Number of Clusters")
        inertia = []
        k_range = range(1, 11)
        
        for k in k_range:
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            kmeans.fit(X_cluster)
            inertia.append(kmeans.inertia_)
        
        fig_elbow = px.line(x=list(k_range), y=inertia, 
                           title="Elbow Method for Optimal K",
                           labels={'x': 'Number of Clusters', 'y': 'Inertia'})
        st.plotly_chart(fig_elbow, use_container_width=True)
        
        # Clustering with selected k
        k = st.slider("Select number of clusters:", 2, 10, 3)
        
        if st.button("Perform Clustering"):
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            clusters = kmeans.fit_predict(X_cluster)
            
            self.df['cluster'] = clusters
            
            # Cluster visualization
            if len(clustering_features) >= 2:
                fig_cluster = px.scatter(self.df, x=clustering_features[0], y=clustering_features[1],
                                       color='cluster', title="Cluster Visualization")
                st.plotly_chart(fig_cluster, use_container_width=True)
            
            # Cluster characteristics
            st.write("### Cluster Characteristics")
            cluster_stats = self.df.groupby('cluster')[clustering_features].mean()
            st.dataframe(cluster_stats)
            
            # Geospatial cluster visualization
            if all(col in self.df.columns for col in ['latitude', 'longitude']):
                st.write("### Geospatial Cluster Map")
                fig_map = px.scatter_mapbox(self.df, lat="latitude", lon="longitude",
                                          color="cluster", zoom=10, height=400)
                fig_map.update_layout(mapbox_style="open-street-map")
                st.plotly_chart(fig_map, use_container_width=True)

    def run(self):
        """Main method to run the Streamlit app"""
        st.markdown('<h1 class="main-header">🌍 Geospatial Machine Learning Project</h1>', 
                   unsafe_allow_html=True)
        
        st.markdown("""
        <div class="highlight">
        <h3>🎯 Project Overview</h3>
        <p>This project demonstrates a complete machine learning workflow with geospatial data, 
        including data preprocessing, feature engineering, visualization, model training, and clustering analysis.</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Add some additional information in regular Streamlit components for better visibility
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Dataset", "NYC Airbnb", "1000+ listings")
        
        with col2:
            st.metric("Features", "Geospatial", "Lat/Lng coordinates")
            
        with col3:
            st.metric("ML Models", "Multiple", "Classification & Regression")
        
        st.info("👈 **Use the sidebar to navigate through different sections of the project!**")
        
        st.markdown("### 📋 Available Sections:")
        st.markdown("""
        - **Dataset Overview**: Explore the data structure and basic information
        - **Data Preprocessing**: See how missing values and duplicates are handled
        - **Feature Engineering**: Discover new features created from geospatial data
        - **EDA & Visualization**: Interactive charts and maps
        - **Model Training**: Machine learning algorithms and evaluation
        - **Clustering Analysis**: K-means clustering with geospatial visualization
        """)
        
        # Sidebar for navigation
        st.sidebar.title("Navigation")
        app_section = st.sidebar.radio("Go to:", [
            "Dataset Overview", 
            "Data Preprocessing", 
            "Feature Engineering", 
            "EDA & Visualization", 
            "Model Training", 
            "Clustering Analysis"
        ])
        
        # Load dataset
        if self.df is None:
            self.load_dataset()
        
        # Navigation
        if app_section == "Dataset Overview":
            st.header("📁 Dataset Overview")
            st.write("### First 10 Rows")
            # Convert dataframe for display to avoid Arrow issues
            display_df = self.df.copy()
            for col in display_df.columns:
                if display_df[col].dtype == 'object':
                    display_df[col] = display_df[col].astype(str)
            st.dataframe(display_df.head(10))
            
            st.write("### Dataset Information")
            col1, col2 = st.columns(2)
            with col1:
                st.write("**Data Types:**")
                st.write(self.df.dtypes)
            with col2:
                st.write("**Column Names:**")
                st.write(list(self.df.columns))
        
        elif app_section == "Data Preprocessing":
            self.data_preprocessing()
        
        elif app_section == "Feature Engineering":
            self.feature_engineering()
        
        elif app_section == "EDA & Visualization":
            self.exploratory_data_analysis()
        
        elif app_section == "Model Training":
            self.model_training()
        
        elif app_section == "Clustering Analysis":
            self.clustering_analysis()
        
        # Project explanation
        st.sidebar.markdown("---")
        st.sidebar.header("Project Explanation")
        
        with st.sidebar.expander("💡 Thinking Behind the Code"):
            st.markdown("""
            **Dataset Selection Strategy:**
            - Chose Airbnb NYC data for rich geospatial features
            - Fallback to synthetic data ensures reliability
            
            **Data Preprocessing:**
            - Robust missing value handling (median for numeric, mode for categorical)
            - Automatic duplicate removal
            - Flexible handling of various data types
            
            **Feature Engineering:**
            - Geospatial features: distance calculations, borough mapping
            - Interaction features: ratios and derived metrics
            - Automated encoding for categorical variables
            
            **Model Selection Rationale:**
            - Random Forest: Handles non-linear relationships, robust to outliers
            - Logistic/Linear Regression: Interpretable baseline models
            - Automatic problem type detection (classification vs regression)
            
            **Evaluation Strategy:**
            - Comprehensive metrics for each problem type
            - Feature importance analysis
            - Cross-validation ready structure
            
            **Geospatial Focus:**
            - Interactive maps for data exploration
            - Coordinate-based feature engineering
            - Spatial clustering analysis
            """)


# Main execution
if __name__ == "__main__":
    # Create and run the app
    app = GeospatialMLProject()
    app.run()
