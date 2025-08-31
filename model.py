from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow.keras.applications.mobilenet_v2 import MobileNetV2, preprocess_input
from tensorflow.keras.preprocessing import image
from sklearn.metrics.pairwise import cosine_similarity
from PIL import Image
import io
import os

app = Flask(__name__)
CORS(app)  # This enables CORS for all routes, allowing the front end to communicate.

# --- Global Variables for our database and model ---
product_database = []
embedding_model = None

# --- Configuration ---
GALLERY_CSV = 'gallery.csv'
QUERIES_CSV = 'queries.csv'
GALLERY_IMAGES_DIR = 'gallery'
QUERIES_IMAGES_DIR = 'queries'

# --- Model Loading and Database Generation ---
def build_embedding_model():
    """Loads a pre-trained MobileNetV2 model for feature extraction."""
    global embedding_model
    if embedding_model is None:
        base_model = MobileNetV2(weights='imagenet', include_top=False, pooling='avg')
        embedding_model = base_model
        print("Pre-trained MobileNetV2 model loaded successfully.")

def get_image_embedding(img):
    """
    Takes a PIL Image object and returns its embedding vector.
    """
    img = img.resize((224, 224))
    x = image.img_to_array(img)
    x = np.expand_dims(x, axis=0)
    x = preprocess_input(x)
    embedding = embedding_model.predict(x, verbose=0).flatten()
    return embedding

def create_product_database():
    """
    Generates embeddings for all images in the gallery and stores them.
    This function is run once when the server starts.
    """
    global product_database
    if product_database:
        return
        
    try:
        gallery_df = pd.read_csv(GALLERY_CSV)
        print(f"Generating embeddings for {len(gallery_df)} gallery products...")
        
        for index, row in gallery_df.iterrows():
            img_path = os.path.join(GALLERY_IMAGES_DIR, row['img_path'])
            try:
                # Assuming img_path in CSV is relative to the gallery directory
                with Image.open(img_path) as img:
                    embedding = get_image_embedding(img)
                    product_database.append({
                        'product_id': row['product_id'],
                        'img_path': img_path,
                        'embedding': embedding
                    })
            except FileNotFoundError:
                print(f"Warning: Image file not found for {img_path}. Skipping.")
        
        print(f"Database of {len(product_database)} products created with embeddings.")
    
    except FileNotFoundError:
        print(f"Error: The file '{GALLERY_CSV}' was not found. Please check the path.")
        exit()

# --- ROUTES FOR THE WEB APPLICATION ---
@app.route('/')
def serve_frontend():
    """
    Serves the main HTML file for the front end.
    """
    return send_from_directory('.', 'index.html')

@app.route('/static/<path:filename>')
def serve_images(filename):
    """
    Serves images from the gallery directory to the front end.
    """
    return send_from_directory(GALLERY_IMAGES_DIR, filename)

# --- API Endpoint ---
@app.route('/search', methods=['POST'])
def search_products():
    """
    API endpoint to search for similar products.
    Accepts an image file or URL, finds similar products, and returns a JSON response.
    """
    # 1. Get query image data from the request
    img = None
    if 'file' in request.files:
        file = request.files['file']
        img = Image.open(io.BytesIO(file.read()))
    elif 'url' in request.json:
        # Placeholder for URL processing (requires a library like requests)
        # For this example, we'll use a pre-existing image from queries.csv
        query_df = pd.read_csv(QUERIES_CSV)
        random_query = query_df.sample(1).iloc[0]
        query_path = os.path.join(QUERIES_IMAGES_DIR, random_query['img_path'])
        
        # Crop the image using the bounding box for better accuracy
        img = Image.open(query_path)
        bbox = (random_query['bbox_x'], random_query['bbox_y'], random_query['bbox_w'], random_query['bbox_h'])
        # Cropping requires bbox to be (left, upper, right, lower)
        img = img.crop((bbox[0], bbox[1], bbox[0] + bbox[2], bbox[1] + bbox[3]))
        
        print(f"Simulating URL search with a random query image: {query_path}")
    else:
        return jsonify({"error": "No image file or URL provided"}), 400

    # 2. Generate embedding for the query image
    try:
        query_embedding = get_image_embedding(img)
    except Exception as e:
        return jsonify({"error": f"Failed to process image: {e}"}), 500

    # 3. Find the top N similar products
    similarities = []
    for product in product_database:
        similarity = cosine_similarity([query_embedding], [product['embedding']])[0][0]
        similarities.append({
            'product_id': product['product_id'],
            'img_path': product['img_path'],
            'similarity_score': float(similarity)
        })

    # Sort and return top 5 results
    similarities.sort(key=lambda x: x['similarity_score'], reverse=True)
    top_results = similarities[:5]

    return jsonify({"similar_products": top_results})

# --- Server Startup ---
if __name__ == '__main__':
    build_embedding_model()
    create_product_database()
    app.run(port=5000)
