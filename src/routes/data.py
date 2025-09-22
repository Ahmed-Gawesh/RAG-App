from fastapi import APIRouter, Depends, UploadFile, status
from fastapi.responses import JSONResponse
from helpers.config import get_settings, Settings
import os
from controllers import ProjectContoller, DataController, ProcessController
import aiofiles
from models import ResponseSignal
import logging
from .schemas.data import ProcessRequest

logger = logging.getLogger('uvicorn.error')


data_router = APIRouter()

@data_router.post("/upload/{project_id}")
async def upload_data(project_id: str, file: UploadFile,
                      app_settings: Settings = Depends(get_settings)):
    
    data_obj = DataController()
    
    is_valid, signal_res = data_obj.validate_uploaded_file(file= file)

    if not is_valid:
        return JSONResponse(
            content={"signal": signal_res, "valid": is_valid}, 
                            status_code=status.HTTP_400_BAD_REQUEST) 
    
    # project_dir_path = ProjectContoller().get_project_dir(project_id=project_id)
    file_path, file_id = data_obj.generate_unique_filepath(
        original_filename=file.filename, 
        project_id=project_id
    )
    
    try:
        async with aiofiles.open(file_path, 'wb') as f: 
            while chunk := await file.read(app_settings.FILE_DEFAULT_CHUNK_SIZE):
                await f.write(chunk)
    except Exception as e:
        
        logger.error(f'error while uploading file: {e}')
        return JSONResponse(
            content={"signal": signal_res}, 
                        status_code=status.HTTP_400_BAD_REQUEST)
     
    return JSONResponse(
            content={"signal": ResponseSignal.FILE_UPLOAD_SUCCESS.value,
                     "File_Id": file_id} 
                            ) 


@data_router.post("/process/{project_id}")
async def process_endpoint(project_id: str, process_request:ProcessRequest):

    file_id = process_request.file_id
    chunk_size= process_request.chunk_size
    overlap_size = process_request.overlap_size
    
    process_controller = ProcessController(project_id=project_id)

    file_content = process_controller.get_content_file(file_id=file_id)

    file_chunks = process_controller.get_process_file(
        file_id=file_id,
        file_content=file_content,
        chunk_size= chunk_size,
        overlap_size=overlap_size)
    
    if file_chunks is None or len(file_chunks) == 0:
        return JSONResponse(
            content={"signal": ResponseSignal.PROCESSING_FAILED.value} )
    
    return file_chunks
    

