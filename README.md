# VendorBill AI (`vendor-bill-ai`)

Production-ready FastAPI application that ingests vendor bills in multiple formats (PDF, scanned PDF, JPG/JPEG, PNG, handwritten bills, and Excel `.xlsx`), extracts invoice data using OCR and OpenAI Vision API, normalizes everything into one common `BillSchema`, validates financial calculations, and persists records and audit logs in MySQL.

## Architecture

Modular NestJS-inspired architecture under `app/`:
- `app/main.py`: FastAPI `create_app()`, middleware/exception registration, and root router mounting
- `app/app_module.py`: Aggregates feature module routers under `/api/v1`
- `app/core/`: `config.py`, `dependencies.py` (`Db`, `AppSettings`), `exceptions.py`, `response.py` (`ApiResponse`, `api_response`, `api_error_response`)
- `app/database/`: `base.py` (`Base`, timestamp helpers), `session.py` (`get_engine`, `get_db`), `models.py` (central model registry), `seed.py`
- `app/helpers/`: `constants.py`, `file_upload.py`, `date_helper.py`, `decimal_helper.py`, `openai_client.py`
- `app/modules/bills/`: `bill_module.py`, `bill_controller.py`, `bill_service.py`, `bill_repository.py`, `bill_dto.py`, `bill_entity.py`, and `extraction/` (`document_reader.py`, `pdf_extractor.py`, `image_extractor.py`, `excel_extractor.py`, `ocr_service.py`, `ai_extractor.py`, `normalizer.py`, `validator.py`)
- `app/modules/vendors/`: `vendor_entity.py`, `vendor_dto.py`, `vendor_repository.py`, `vendor_service.py`
- `migrations/`: Alembic migrations for MySQL

## Setup Instructions

### 1. Create Virtual Environment & Install Dependencies

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env` and update your MySQL credentials and OpenAI API key:

```bash
cp .env.example .env
```

Required variables in `.env`:
- `DATABASE_URL=mysql+pymysql://root:password@localhost:3306/vendor_bill_ai`
- `OPENAI_API_KEY=sk-...`
- `OPENAI_MODEL=gpt-4o`

Optional OCR setting (if Tesseract is not on PATH):
- `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe`

### 3. Create MySQL Database & Run Alembic Migrations

```sql
CREATE DATABASE vendor_bill_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

```bash
alembic upgrade head
python -m app.database.seed
```

### 4. Run the Application

```bash
uvicorn app.main:app --reload
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

## Implemented APIs

### 1. Upload Bill and Extract Data
- **POST** `/api/v1/bills/upload` (`multipart/form-data`)
  - `vendor_id` (int)
  - `bill_file` (file: `.pdf`, `.jpg`, `.jpeg`, `.png`, `.xlsx`, `.xls`)

### 2. List Bills
- **GET** `/api/v1/bills`
  - Query params: `page`, `page_size`, `invoice_number`, `vendor_name`, `vendor_id`, `processing_status`, `invoice_date_from`, `invoice_date_to`

## Running Tests

```bash
pytest -v
```
