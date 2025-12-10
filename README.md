# OCR KTP and NPWP API

FastAPI-based REST API for extracting data from Indonesian KTP (Kartu Tanda Penduduk) and NPWP (Nomor Pokok Wajib Pajak) documents using OCR.

## Features

- Extract data from KTP images (16 fields)
- Extract data from NPWP images (11 fields)
- NPWP format validation
- GPU support (CUDA) when available
- Model caching for improved performance

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the API:
```bash
python app.py
```

Or using uvicorn directly:
```bash
uvicorn app:app --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

## API Endpoints

### Root
- **GET** `/` - API information

### Health Check
- **GET** `/health` - Health check endpoint

### Extract KTP
- **POST** `/extract/ktp`
  - **Content-Type**: `multipart/form-data`
  - **Body**: Image file (jpg, jpeg, png)
  - **Response**: JSON with extracted KTP fields

### Extract NPWP
- **POST** `/extract/npwp`
  - **Content-Type**: `multipart/form-data`
  - **Body**: Image file (jpg, jpeg, png)
  - **Response**: JSON with extracted NPWP fields

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Example Usage

### Using curl

**Extract KTP:**
```bash
curl -X POST "http://localhost:8000/extract/ktp" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@ktp_image.jpg"
```

**Extract NPWP:**
```bash
curl -X POST "http://localhost:8000/extract/npwp" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@npwp_image.jpg"
```

### Using Python requests

```python
import requests

# Extract KTP
with open("ktp_image.jpg", "rb") as f:
    response = requests.post(
        "http://localhost:8000/extract/ktp",
        files={"file": f}
    )
    print(response.json())

# Extract NPWP
with open("npwp_image.jpg", "rb") as f:
    response = requests.post(
        "http://localhost:8000/extract/npwp",
        files={"file": f}
    )
    print(response.json())
```

## Response Format

### Success Response (KTP)
```json
{
  "success": true,
  "data": {
    "nik": "...",
    "nama": "...",
    "tempat_tanggal_lahir": "...",
    "jenis_kelamin": "...",
    "golongan_darah": "...",
    "alamat": "...",
    "rt/rw": "...",
    "kel_desa": "...",
    "kecamatan": "...",
    "agama": "...",
    "status_perkawinan": "...",
    "pekerjaan": "...",
    "kewarganegaraan": "...",
    "berlaku_hingga": "...",
    "provinsi": "...",
    "kabupaten": "...",
    "tanggal_pembuatan": "..."
  }
}
```

### Success Response (NPWP)
```json
{
  "success": true,
  "data": {
    "npwp": "...",
    "npwp16": "...",
    "nama": "...",
    "alamat": "...",
    "jalan": "...",
    "rt/rw": "...",
    "desa": "...",
    "kecamatan": "...",
    "kabupaten": "...",
    "provinsi": "...",
    "kpp": "..."
  }
}
```

### Error Response
```json
{
  "detail": "Error message here"
}
```

## Models

The API uses pre-trained Donut models from Hugging Face:
- KTP: `aryathaullah/donut_ktp_itpi_v1`
- NPWP: `aryathaullah/donut_npwp_itpi_v1`

Models are automatically downloaded on first use and cached for subsequent requests.

