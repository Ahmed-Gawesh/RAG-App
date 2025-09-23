from .BaseDataModel import BaseDataModel
from .enums.DataBaseEnums import DataBaseEnums
from .db_schemas.Project import Project


class ProjectModel(BaseDataModel):
    def __init__(self, db_client):
        super().__init__(db_client)
        self.collection = self.db_client[DataBaseEnums.COLLECTION_PROJECT_NAME.value]

    async def create_project(self, project: Project):
        res = await self.collection.insert_one(project.dict(by_alias=True, exclude_unset=True))
        project._id = res.inserted_id
        return project

    async def get_or_create_project(self, project_id: str):
        
        record = await self.collection.find_one({
            "project_id":project_id
        })

        if record:
            print(f"found existing project: {record}")
            return Project(**record)

        if record is None:
            project = Project(project_id= project_id)
            project = await self.create_project(project= project)

            return project
        
        return Project(**record) # converte record dict to project type means takes every element in dict and put in project
        
    async def get_all_projects(self, page:int=1, page_size: int= 10):
        
        total_documents = await self.collection.count_documents({})

        #calc number of pages
        total_pages = total_documents // page_size
        if total_documents % page_size > 0:
            total_pages +=1
        
        cursor = self.collection.find().skip((page-1) * page_size).limit(page_size)
        projects =[]
        async for document in cursor:
            projects.append(Project(**document))

        return projects, total_pages
