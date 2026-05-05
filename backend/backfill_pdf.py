import asyncio
from sqlalchemy import select
from app.database import async_session
from app.models.phase_artifact import PhaseArtifact
from app.services import report_builder
import sys

async def main():
    project_id = "f420f1b6-9087-4dd2-b1dd-a23cfaba85f1"
    
    async with async_session() as db:
        result = await db.execute(
            select(PhaseArtifact)
            .where(PhaseArtifact.project_id == project_id)
            .where(PhaseArtifact.phase == "REPORT_GENERATION")
            .where(PhaseArtifact.artifact_type == "report")
            .order_by(PhaseArtifact.created_at.desc())
            .limit(1)
        )
        artifact = result.scalar_one_or_none()
        
        if not artifact:
            print("Artifact not found!")
            return
            
        content = dict(artifact.content)
        
        if "pdf_file_path" in content:
            print("PDF already generated:", content["pdf_file_path"])
            return
            
        markdown = content.get("markdown", "")
        if not markdown:
            print("No markdown found in artifact!")
            return
            
        print("Generating PDF...")
        pdf_path = await report_builder.save_pdf_report(project_id, markdown)
        print(f"Saved PDF to {pdf_path}")
        
        content["pdf_file_path"] = pdf_path
        artifact.content = content
        
        await db.commit()
        print("Database updated!")

if __name__ == "__main__":
    asyncio.run(main())
