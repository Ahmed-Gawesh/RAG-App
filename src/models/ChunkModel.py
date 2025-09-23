from .BaseDataModel import BaseDataModel
from .enums.DataBaseEnums import DataBaseEnums
from .db_schemas.data_chunk import DataChunk
from bson.objectid import ObjectId
from pymongo import InsertOne

class ChunkModel(BaseDataModel):
    def __init__(self, db_client):
        super().__init__(db_client)
        self.collection = self.db_client[DataBaseEnums.COLLECTION_CHUNK_NAME.value]

    async def create_chunk(self, chunk: DataChunk):
        res = await self.collection.insert_one(chunk.dict(by_alias=True, exclude_unset=True))
        chunk._id = res.inserted_id

        return chunk
    
    async def get_chunk(self, chunk_id:str):
        res = await self.collection.find_one({
            "chunk_id": ObjectId(chunk_id)
        })

        if res is None:
            return None
    
        return DataChunk(**res) # unbacking
    
    async def insert_many_chunks(self, chunks:list, batch_size:int = 100):
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i+batch_size]

            operations = [
                InsertOne(chunk.dict(by_alias=True, exclude_unset=True))
                for chunk in batch
            ]
            await self.collection.bulk_write(operations)
        
        return len(chunks)
    
    async def delete_chunks_by_project_id(self, project_id:ObjectId):
        res = await self.collection.delete_many({
            "chunk_project_id":project_id
        })

        return res.deleted_count

