#!/bin/bash
set -e

echo "🔧 Installing system dependencies for GDAL..."
apt-get update && apt-get install -y gdal-bin libgdal-dev

echo "✅ GDAL installed successfully."
