from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from backend.database.session import get_session


DbSession = Annotated[Session, Depends(get_session)]
