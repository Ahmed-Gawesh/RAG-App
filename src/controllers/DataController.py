from .BaseController import BaseController
from .ProjectController import ProjectContoller
from models import ResponseSignal
from fastapi import UploadFile
import os
import re

class DataController(BaseController):
    def __init__(self):
        super().__init__()
        self.size_scale = 1048576 # for converte

    def validate_uploaded_file(self, file: UploadFile):

        if file.content_type not in self.app_settings.FILE_ALLOWED_TYPES:
            return False, ResponseSignal.FILE_TYPE_NOT_SUPPORTED.value
        # converte MB to bytes
        if file.size > self.app_settings.FIXED_SIZE * self.size_scale: 
            return False, ResponseSignal.FILE_SIZE_EXCEEDED.value
        
        return True, ResponseSignal.FILE_UPLOAD_SUCCESS.value
    
    def generate_unique_filepath(self, original_filename:str, project_id:str):
        random_filename = self.generate_random_string()
        project_path = ProjectContoller().get_project_dir(project_id= project_id)

        cleaned_file_name = self.get_clean_filename(
            original_filename= original_filename,
            )
        
        new_file_path = os.path.join(
            project_path, 
            random_filename + "_" + cleaned_file_name)
        
        final_key = random_filename # for put the save value if file doesn't exisit.    

        while os.path.exists(new_file_path):
            final_key = self.generate_random_string()
            new_file_path = os.path.join(project_path,
                                         final_key + "_" + cleaned_file_name)

        return new_file_path, final_key + "_" + cleaned_file_name

    def get_clean_filename(self, original_filename: str):
        cleaned_txt = re.sub(r'[^\w.]', '', original_filename.strip())
        cleaned_txt = cleaned_txt.replace(" ", "_")
        return cleaned_txt