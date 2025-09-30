from fastapi import APIRouter, Depends, UploadFile, status, Request
from fastapi.responses import JSONResponse
from helpers.config import get_settings, Settings
import os
from controllers import ProjectContoller, DataController, ProcessController
import aiofiles
from models import ResponseSignal
import logging
from .schemas.data import ProcessRequest
from models.ProjectModel import ProjectModel
from models.db_schemas.data_chunk import DataChunk
from models.ChunkModel import ChunkModel
from models.AssetModel import AssetModel
from models.db_schemas.assets import Asset
from models import AssetTypeEnums

logger = logging.getLogger('uvicorn.error')


data_router = APIRouter()

@data_router.post("/upload/{project_id}")
async def upload_data(request: Request, project_id: str, file: UploadFile,
                      app_settings: Settings = Depends(get_settings)):
    
    project_model = await ProjectModel.create_instance(db_client=request.app.db_client)

    project = await project_model.get_or_create_project(project_id=project_id)
    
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
     
    asset_model = await AssetModel.create_instance(
        db_client= request.app.db_client
    )

    asset_schema = Asset(
        asset_project_id = project.id, 
        asset_type = AssetTypeEnums.FILE.value,
        asset_name = file_id,
        asset_size = os.path.getsize(file_path)
    )

    asset_record = await asset_model.create_asset(asset=asset_schema)

    return JSONResponse(
            content={"signal": ResponseSignal.FILE_UPLOAD_SUCCESS.value,
                    "File_Id": str(asset_record.id),
                    } 
                ) 


@data_router.post("/process/{project_id}")
async def process_endpoint(request: Request ,project_id: str, process_request:ProcessRequest):

    file_id = process_request.file_id
    chunk_size= process_request.chunk_size
    overlap_size = process_request.overlap_size
    do_reset = process_request.do_reset

    project_model = await ProjectModel.create_instance(db_client=request.app.db_client)

    project = await project_model.get_or_create_project(project_id=project_id)
    
    asset_model = await AssetModel.create_instance(
            db_client= request.app.db_client
            )

    project_file_ids=[]
    if process_request.file_id:
       asset_record =  await asset_model.get_asset_record(
                        asset_project_id= project.id,
                        asset_name = process_request.file_id
                    )
       if asset_record is None:   
            return JSONResponse(
                status_code= status.HTTP_400_BAD_REQUEST,
                content={"signal": ResponseSignal.NOT_FOUND_FILES.value} 
                ) 
       
       project_file_ids = {
           asset_record.id: asset_record.asset_name
           }
    
    else:
        project_files = await asset_model.get_all_project_assets(
            asset_project_id= project.id,
            asset_type= AssetTypeEnums.FILE.value
        ) 

        project_file_ids = {
            record.id: record.asset_name
            for record in project_files
        }

    if len(project_file_ids) == 0:
            return JSONResponse(
                status_code= status.HTTP_400_BAD_REQUEST,
                content={"signal": ResponseSignal.NOT_FOUND_FILES.value} 
                ) 

    
    process_controller = ProcessController(project_id=project_id)
    
    chunk_model = await ChunkModel.create_instance(
        db_client= request.app.db_client
    )

    if do_reset == 1:
        _ = await chunk_model.delete_chunks_by_project_id(project_id=project_id)

    num_records = 0
    num_files = 0

    for asset_id, file_id in project_file_ids.items():
        file_content = process_controller.get_content_file(file_id=file_id)

        if file_content is None:
            logger.error(f"error while processing file: {file_id}")
            continue

        file_chunks = process_controller.get_process_file(
            file_id=file_id,
            file_content=file_content,
            chunk_size= chunk_size,
            overlap_size=overlap_size)
        
        if file_chunks is None or len(file_chunks) == 0:
            return JSONResponse(
                content={"signal": ResponseSignal.PROCESSING_FAILED.value} )
        
        file_chunks_records=[
            DataChunk(
                chunk_text= chunk.page_content, 
                chunk_metadata = chunk.metadata,
                chunk_order=i+1,
                chunk_project_id = project.id,
                chunk_asset_id = asset_id
            )
            for i, chunk in enumerate(file_chunks)
        ]


        num_records += await chunk_model.insert_many_chunks(chunks= file_chunks_records)
        num_files +=1
    
    return JSONResponse(
            content={"signal": ResponseSignal.PROCESSING_SUCCESS.value,
                    "Number_Records": num_records,
                    "Processed_Files": num_files
                    } 
                ) 
    

