import pandas as pd
import pickle

from pathlib import Path

from sklearn.model_selection import train_test_split

from sklearn.compose import ColumnTransformer

from sklearn.pipeline import Pipeline

from sklearn.preprocessing import OneHotEncoder

from sklearn.impute import SimpleImputer

from sklearn.ensemble import RandomForestRegressor

from sklearn.metrics import mean_absolute_error
from sklearn.metrics import r2_score


BASE_DIR = Path(__file__).resolve().parent

DATA_PATH = BASE_DIR / r"C:\Users\prana\Downloads\smart crop prection\crop_yield_dataset (1).csv"

MODEL_PATH = BASE_DIR / "crop_yield_model.pkl"


FEATURES = [

    "Crop",
    "Region",
    "Soil_Type",
    "Soil_pH",
    "Rainfall_mm",
    "Temperature_C",
    "Humidity_pct",
    "Fertilizer_Used_kg",
    "Irrigation",
    "Pesticides_Used_kg",
    "Planting_Density",
    "Previous_Crop"
]


TARGET = "Yield_ton_per_ha"


df = pd.read_csv(DATA_PATH)


X = df[FEATURES]

y = pd.to_numeric(
    df[TARGET],
    errors="coerce"
)


valid = y.notna()

X = X.loc[valid]

y = y.loc[valid]


categorical = [

    "Crop",
    "Region",
    "Soil_Type",
    "Irrigation",
    "Previous_Crop"
]


numeric = [

    "Soil_pH",
    "Rainfall_mm",
    "Temperature_C",
    "Humidity_pct",
    "Fertilizer_Used_kg",
    "Pesticides_Used_kg",
    "Planting_Density"
]


preprocessor = ColumnTransformer(

    transformers=[

        (
            "categorical",

            Pipeline([
                (
                    "imputer",
                    SimpleImputer(
                        strategy="most_frequent"
                    )
                ),

                (
                    "encoder",
                    OneHotEncoder(
                        handle_unknown="ignore"
                    )
                )
            ]),

            categorical
        ),

        (
            "numeric",

            Pipeline([
                (
                    "imputer",
                    SimpleImputer(
                        strategy="median"
                    )
                )
            ]),

            numeric
        )
    ]
)


model = Pipeline([

    (
        "preprocessor",
        preprocessor
    ),

    (
        "regressor",

        RandomForestRegressor(
            n_estimators=300,
            random_state=42,
            n_jobs=-1
        )
    )
])


X_train, X_test, y_train, y_test = train_test_split(

    X,
    y,

    test_size=0.20,

    random_state=42
)


model.fit(
    X_train,
    y_train
)


prediction = model.predict(X_test)


mae = mean_absolute_error(
    y_test,
    prediction
)


r2 = r2_score(
    y_test,
    prediction
)


print("Model Training Completed")

print(
    "MAE:",
    round(mae, 4)
)

print(
    "R2 Score:",
    round(r2, 4)
)


with open(
    MODEL_PATH,
    "wb"
) as file:

    pickle.dump(
        model,
        file
    )


print(
    "Model saved:",
    MODEL_PATH
)