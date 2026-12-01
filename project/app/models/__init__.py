"""
Import semua model di sini supaya:
1. Flask-Migrate (Alembic) bisa mendeteksi semua tabel saat `flask db migrate`
2. Import model jadi lebih singkat: from app.models import User, Product, dst
"""

from app.models.user import User
from app.models.product import Product
from app.models.raw_material import RawMaterial
from app.models.recipe import Recipe, RecipeDetail
from app.models.sale import Sale
from app.models.prediction import Prediction
from app.models.model_training import ModelTraining
from app.models.waste import Waste
from app.models.setting import Setting
from app.models.import_history import ImportHistory
from app.models.rencana_belanja import RencanaBelanja, RencanaBelanjaDetail

__all__ = [
    "User", "Product", "RawMaterial", "Recipe", "RecipeDetail",
    "Sale", "Prediction", "ModelTraining", "Waste", "Setting", "ImportHistory",
    "RencanaBelanja", "RencanaBelanjaDetail",
]
