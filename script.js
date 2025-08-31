document.getElementById('image-upload').addEventListener('change', handleImageUpload);
document.getElementById('search-btn').addEventListener('click', searchProducts);

function handleImageUpload(event) {
    const file = event.target.files[0];
    const preview = document.getElementById('image-preview');
    if (file) {
        preview.src = URL.createObjectURL(file);
        preview.style.display = 'block';
    } else {
        preview.style.display = 'none';
    }
}

async function searchProducts() {
    const fileInput = document.getElementById('image-upload');
    const urlInput = document.getElementById('image-url');
    const loadingState = document.getElementById('loading-state');
    const resultsList = document.getElementById('results-list');

    resultsList.innerHTML = '';
    loadingState.classList.remove('hidden');

    let imageData;
    if (fileInput.files.length > 0) {
        imageData = fileInput.files[0];
    } else if (urlInput.value) {
        imageData = urlInput.value;
    } else {
        alert('Please upload an image or enter a URL.');
        loadingState.classList.add('hidden');
        return;
    }
    
    // This is where you would make a request to your back-end API
    // The back-end will handle the image matching logic
    // The API call below is a placeholder
    try {
        const response = await fetch('YOUR_BACKEND_API_ENDPOINT', {
            method: 'POST',
            body: imageData instanceof File ? imageData : JSON.stringify({ url: imageData }),
            headers: imageData instanceof File ? {} : { 'Content-Type': 'application/json' },
        });

        if (!response.ok) {
            throw new Error('Network response was not ok');
        }

        const data = await response.json();
        displayResults(data.similarProducts);
    } catch (error) {
        console.error('Error fetching similar products:', error);
        alert('Failed to search for products. Please try again.');
    } finally {
        loadingState.classList.add('hidden');
    }
}

function displayResults(products) {
    const resultsList = document.getElementById('results-list');
    if (products.length === 0) {
        resultsList.innerHTML = '<p>No similar products found.</p>';
        return;
    }

    products.forEach(product => {
        const productDiv = document.createElement('div');
        productDiv.className = 'product-card';
        productDiv.innerHTML = `
            <h4>${product.name}</h4>
            <p><strong>Category:</strong> ${product.category}</p>
            <p><strong>Similarity Score:</strong> ${product.similarity.toFixed(2)}</p>
        `;
        resultsList.appendChild(productDiv);
    });
}