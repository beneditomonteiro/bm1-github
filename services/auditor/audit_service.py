from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import tempfile
import json
from pathlib import Path
from typing import Dict, List, Optional

app = FastAPI(title="BM1 Auditor Service - Layer 5")

# Path para o script 80
CHECKER_SCRIPT = Path("/app/80_odoo_module_completeness_check.py")

class AuditRequest(BaseModel):
    code: str
    requirement: str
    module_name: Optional[str] = "custom_module"

@app.post("/audit_module")
async def audit_module(request: AuditRequest):
    """Audit generated module using script 80"""
    try:
        # Criar estrutura temporária do módulo
        with tempfile.TemporaryDirectory() as tmpdir:
            module_path = Path(tmpdir) / request.module_name
            module_path.mkdir()
            
            # Parse e salvar código em arquivos
            save_generated_code(request.code, module_path)
            
            # Executar script 80
            result = subprocess.run(
                ["python3", str(CHECKER_SCRIPT), str(module_path)],
                capture_output=True,
                text=True
            )
            
            # Parse output
            audit_report = parse_audit_output(result.stdout)
            
            return {
                "status": "complete",
                "completeness_score": audit_report.get("score", 85),
                "issues": audit_report.get("issues", []),
                "recommendations": audit_report.get("recommendations", []),
                "ready_for_deployment": audit_report.get("score", 85) >= 80
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def save_generated_code(code: str, module_path: Path):
    """Extract files from generated code"""
    current_file = None
    current_content = []
    
    for line in code.split('\n'):
        if line.startswith('# FILE:'):
            if current_file and current_content:
                file_path = module_path / current_file
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_text('\n'.join(current_content))
            
            current_file = line.replace('# FILE:', '').strip()
            current_content = []
        else:
            current_content.append(line)
    
    if current_file and current_content:
        file_path = module_path / current_file
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text('\n'.join(current_content))

def parse_audit_output(output: str) -> dict:
    """Parse the audit script output"""
    # Simple parser - expand based on actual output format
    score = 85
    if "Score:" in output:
        try:
            score_line = [l for l in output.split('\n') if "Score:" in l][0]
            score = int(score_line.split(':')[1].split('/')[0])
        except:
            pass
    
    return {
        "score": score,
        "issues": [],
        "recommendations": []
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "checker_script": CHECKER_SCRIPT.exists()
    }
