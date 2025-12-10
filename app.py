import re
import torch
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from transformers import DonutProcessor, VisionEncoderDecoderModel
from PIL import Image
import io
from functools import lru_cache

app = FastAPI(
    title="OCR KTP and NPWP API",
    description="API for extracting data from Indonesian KTP and NPWP documents using OCR",
    version="1.0.0"
)

# Device configuration
device = "cuda" if torch.cuda.is_available() else "cpu"

# Cache models to avoid reloading on every request
@lru_cache(maxsize=1)
def load_ktp_models():
    """Load KTP processor and model (cached)"""
    processor = DonutProcessor.from_pretrained("aryathaullah/donut_ktp_itpi_v1", use_fast=True)
    model = VisionEncoderDecoderModel.from_pretrained("aryathaullah/donut_ktp_itpi_v1")
    model.to(device)
    model.eval()
    return processor, model

@lru_cache(maxsize=1)
def load_npwp_models():
    """Load NPWP processor and model (cached)"""
    processor = DonutProcessor.from_pretrained("aryathaullah/donut_npwp_itpi_v1", use_fast=True)
    model = VisionEncoderDecoderModel.from_pretrained("aryathaullah/donut_npwp_itpi_v1")
    model.to(device)
    model.eval()
    return processor, model

# Function to validate NPWP format
def validate_npwp(npwp: str) -> bool:
    pattern = r"^\d{1,2}\.\d{1,3}\.\d{1,4}\.\d-\d{1,3}\.\d{1,3}$"
    return bool(re.match(pattern, npwp))

# Function to process image and extract text
def extract_text(image: Image.Image, processor, model):
    """Extract text from image using Donut model"""
    if image.mode != "RGB":
        image = image.convert("RGB")
    
    task_prompt = "<s_cord-v2>"
    decoder_input_ids = processor.tokenizer(task_prompt, add_special_tokens=False, return_tensors="pt").input_ids
    pixel_values = processor(image, return_tensors="pt").pixel_values

    with torch.no_grad():
        outputs = model.generate(
            pixel_values.to(device),
            decoder_input_ids=decoder_input_ids.to(device),
            max_length=model.decoder.config.max_position_embeddings,
            pad_token_id=processor.tokenizer.pad_token_id,
            eos_token_id=processor.tokenizer.eos_token_id,
            use_cache=True,
            bad_words_ids=[[processor.tokenizer.unk_token_id]],
            return_dict_in_generate=True,
        )

    sequence = processor.batch_decode(outputs.sequences)[0]
    sequence = sequence.replace(processor.tokenizer.eos_token, "").replace(processor.tokenizer.pad_token, "")
    sequence = re.sub(r"<.*?>", "", sequence, count=1).strip()
    return processor.token2json(sequence)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "OCR KTP and NPWP API",
        "version": "1.0.0",
        "endpoints": {
            "ktp": "/extract/ktp",
            "npwp": "/extract/npwp",
            "health": "/health"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "device": device}

@app.post("/extract/ktp")
async def extract_ktp(file: UploadFile = File(...)):
    """
    Extract data from KTP (Kartu Tanda Penduduk) image
    
    Accepts: jpg, jpeg, png images
    Returns: JSON with extracted KTP fields
    """
    # Validate file type
    if file.content_type not in ["image/jpeg", "image/jpg", "image/png"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Please upload a JPEG or PNG image."
        )
    
    try:
        # Read and process image
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
        # Load models (cached)
        ktp_processor, ktp_model = load_ktp_models()
        
        # Extract text
        ktp_result = extract_text(image, ktp_processor, ktp_model)
        
        # Format output according to template
        output_template = {
            "nik": "",
            "nama": "",
            "tempat_tanggal_lahir": "",
            "jenis_kelamin": "",
            "golongan_darah": "",
            "alamat": "",
            "rt/rw": "",
            "kel_desa": "",
            "kecamatan": "",
            "agama": "",
            "status_perkawinan": "",
            "pekerjaan": "",
            "kewarganegaraan": "",
            "berlaku_hingga": "",
            "provinsi": "",
            "kabupaten": "",
            "tanggal_pembuatan": ""
        }
        
        final_result = {key: ktp_result.get(key, "") for key in output_template}
        
        return JSONResponse(content={
            "success": True,
            "data": final_result,
            "results": ktp_result
        })
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing KTP image: {str(e)}"
        )

@app.post("/extract/npwp")
async def extract_npwp(file: UploadFile = File(...)):
    """
    Extract data from NPWP (Nomor Pokok Wajib Pajak) image
    
    Accepts: jpg, jpeg, png images
    Returns: JSON with extracted NPWP fields (if valid format)
    """
    # Validate file type
    if file.content_type not in ["image/jpeg", "image/jpg", "image/png"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Please upload a JPEG or PNG image."
        )
    
    try:
        # Read and process image
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
        # Load models (cached)
        npwp_processor, npwp_model = load_npwp_models()
        
        # Extract text
        npwp_result = extract_text(image, npwp_processor, npwp_model)
        
        # Validate NPWP format
        npwp_value = npwp_result.get("npwp", "")
        if not validate_npwp(npwp_value):
            return JSONResponse(
                status_code=400,
                content={
                    "success": False,
                    "error": "Invalid NPWP format or unable to read NPWP",
                    "extracted_npwp": npwp_value
                }
            )
        
        # Format output according to template
        output_template = {
            "npwp": "",
            "npwp16": "",
            "nama": "",
            "alamat": "",
            "jalan": "",
            "rt/rw": "",
            "desa": "",
            "kecamatan": "",
            "kabupaten": "",
            "provinsi": "",
            "kpp": ""
        }
        
        final_result = {key: npwp_result.get(key, "") for key in output_template}
        
        return JSONResponse(content={
            "success": True,
            "data": final_result
        })
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing NPWP image: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
