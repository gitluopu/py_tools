from pydantic import BaseModel,Field
import json
from typing import Optional
class MyData(BaseModel):
    name:str
    age:int
    money:Optional[str] = Field(description='money amount')
d = {'name':'luopu','age':18,'money':'rich'}
md = MyData(**d)
md.money = "rich1"
tmp = json.loads(json.dumps(md.model_dump()))
md1 = MyData(**tmp)
print(json.dumps(md1.model_dump())) 