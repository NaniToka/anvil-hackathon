from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import uvicorn
from main import run_pipeline, save_output

app = FastAPI(title="Ascent Pipeline API")

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this to your frontend URL
    allow_credentials=False,  # Must be False when allow_origins is "*"
    allow_methods=["*"],
    allow_headers=["*"],
)

class TicketRequest(BaseModel):
    content: str

class PipelineResponse(BaseModel):
    result: str
    output_file: str

@app.post("/api/analyze", response_model=PipelineResponse)
async def analyze_ticket(request: TicketRequest):
    try:
        # Run the pipeline with the provided content
        result = run_pipeline(ticket_content=request.content)
        
        # Save output to disk as well
        output_file = save_output(result, source_ticket="API Input")
        
        return PipelineResponse(
            result=result,
            output_file=str(output_file)
        )
    except Exception as e:
        print(f"Error in pipeline: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/health")
async def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
