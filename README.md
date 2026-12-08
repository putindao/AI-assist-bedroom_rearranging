# Smart Bedroom Assistant

> **Student Team Project — CSC10014: Computational Thinking**  
> An application for analyzing and arranging bedroom furniture using images, a vision-language model (VLM), and layout validation rules.

## Overview

Smart Bedroom Assistant helps users create a 2D floor plan from bedroom photos, review and edit the furniture list, and generate three alternative layouts for different goals. Each proposal is checked against geometric rules and quantitative metrics before it is displayed.

This application was built as an academic project. AI-generated object recognition and layout suggestions may be inaccurate. Review the floor plan and measurements before applying a proposal in a real room.

## Features

- Upload bedroom photos in JPG, JPEG, or PNG format and label each camera angle for multi-view analysis.
- Estimate furniture positions and dimensions on a 2D floor plan using user-provided room dimensions.
- Edit, add, or remove furniture in a data table; normalize coordinates and snap wall-side furniture to a wall when appropriate.
- Generate three layouts: maximize open floor space, place the study area near a window, or create a quiet resting area.
- Check furniture overlap, door swing clearance, room boundaries, and walkway width; display floor-space and occupancy metrics.
- Send validation feedback to the model for layout self-correction (up to three attempts by default).
- Compare before-and-after floor plans, view moving instructions and ergonomic advice, and review a list of missing essentials.

## Technology

- Python 3.12 (recommended; the Docker image uses Python 3.12).
- Streamlit for the web interface.
- OpenAI Python SDK for calling an OpenAI-compatible Chat Completions API that supports image input.
- Qwen VLM as the model configured by default; the endpoint and model name can be changed through environment variables.
- Pandas for editing furniture data and Matplotlib for drawing 2D floor plans.
- A custom geometric rule validator in `validator.py`.

## Workflow

1. The user enters the room width and length and uploads photos from different angles.
2. The VLM combines the images to identify objects, estimate coordinates, and suggest missing essentials.
3. The application normalizes the object list, draws a floor plan, and lets the user edit it.
4. The VLM proposes layouts for each goal. `validator.py` checks each proposal and returns any errors for the model to address.
5. The interface displays metrics, before-and-after floor plans, and moving instructions.

## Project Structure

```text
.
├── app.py              # Streamlit interface and interaction flow
├── config.py           # Configuration and environment variables
├── vlm_engine.py       # VLM calls, room extraction, and layout optimization
├── validator.py        # Coordinate normalization, rules, and metrics
├── visualizer.py       # 2D floor plan rendering with Matplotlib
├── requirement.txt     # Python dependencies
├── Dockerfile          # Container build configuration
├── .env.example        # Environment variable template
```

## Requirements

- Python 3.10 or later (Python 3.12 recommended).
- An OpenAI-compatible API endpoint with a model that supports image input and chat completions.
- A valid API key for the chosen endpoint. The current configuration provides default endpoint and model values; confirm these with your team's API provider.
- Docker (optional), if you want to run the application in a container.

## Installation and Local Usage

### 1. Clone the repository

```bash
git clone <https://github.com/putindao/AI-assist-bedroom_rearranging>
cd AI-assist-bedroom_rearranging
```

### 2. Create a Python environment and install dependencies

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirement.txt
```

Command Promt:

```cmd
py -3.12 -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirement.txt
```

macOS/Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirement.txt
```

### 3. Configure the API

Copy `.env.example` to `.env` and enter your endpoint and API key:

```dotenv
QWEN_API_KEY=your_api_key
QWEN_BASE_URL=https://your-openai-compatible-endpoint/v1
QWEN_MODEL_NAME=your-vision-model
```

`QWEN_BASE_URL` and `QWEN_MODEL_NAME` have defaults in `config.py`; set them explicitly to ensure the application uses the intended configuration. Do not commit a real API key or share it in slides, screenshots, or a public repository. Keep `.env` out of version control.

### 4. Start the application

```bash
streamlit run app.py
```

Open the localhost URL printed by Streamlit in the terminal (usually `http://localhost:8501`). Press `Ctrl+C` to stop the application.

## Run with Docker

From the project directory, build the image:

```bash
docker build -t smart-bedroom-assistant .
```

Start the container and pass the API configuration:

```powershell
docker run --rm -p 8501:8501 `
  -e QWEN_API_KEY="your_api_key" `
  -e QWEN_BASE_URL="https://your-openai-compatible-endpoint/v1" `
  -e QWEN_MODEL_NAME="your-vision-model" `
  smart-bedroom-assistant
```

The command above uses PowerShell syntax. On macOS/Linux, replace the trailing backticks with backslashes. Then open `http://localhost:8501`.

## How to Use

1. Upload photos of the room from the sidebar and select the matching angle label for each photo.
2. Enter the room width (X) and length (Y), in meters.
3. Select **Scan Images & Build Current 2D Layout** to identify furniture and create the initial floor plan.
4. Review the plan, edit rows in the table, or use **Add a Furniture Item** to add furniture.
5. Select **Optimize Layout** to generate three proposals and review their metrics, before-and-after diagrams, and moving instructions.

The supported object categories include beds, desks, wardrobes, chairs, nightstands, bookshelves, shoe racks, toilets, doors, windows, and other items. The application represents objects as rectangles on a 2D floor plan; it does not create an exact 3D model.

## Current Limitations

- Positions and dimensions inferred from photos are estimates; results depend on camera angles, image quality, and model responses.
- Users must enter room dimensions and verify detected objects, especially doors, windows, and door swing clearance.
- The validator uses 2D rectangles and simplified geometric rules. It does not model object height, the real door swing mechanism, design-code requirements for walkways, or complex furniture shapes.
- The optimization loop makes up to three attempts by default. If it cannot find a layout that satisfies all rules, the application displays the last proposal and any remaining errors.
- An internet connection and an available VLM endpoint are required for image recognition and layout generation.
- Uploaded images are sent to the configured API for processing. Only upload images you are authorized to share, and follow the endpoint provider's data policies.

## Team Members

| Sample Name | Sample Student ID | Responsibility |
|---|---:|---|
| Trần Minh Thạch | 25127497 | VLM integration and image processing (`vlm_engine.py`) |
| Đào Nhật Tân | 25127136 | Layout validation rules and metrics (`validator.py`) |
| Lê Nguyễn Bảo Minh | 25127093 | 2D floor plan visualization (`visualizer.py`) |
| Trần Khánh Đăng | 25127290 | Streamlit interface and integration (`app.py`) |

**Sample instructor:** Vo Nhat Tan  
**Sample institution:** University of Science, Vietnam National University Ho Chi Minh City  
**Sample term:** Semester 1, Academic Year 2026–2027