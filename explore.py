import pandas as pd
import numpy as np
df = pd.read_parquet("data/order_features.parquet")
#general description of the data 
print(df.shape)
print(df.isna().sum())
print(df.describe().T)
#data that raises suspision here : the data for didtance is more than taht of barzil which is impossible as we are working
# with data that falls within the country  
print((df["distance_km"] > 4500).sum())
print(df.loc[df["distance_km"] > 4500, ["customer_state", "seller_state", "distance_km"]].head(10))
#set only the impossible data to nan for distance 
df.loc[df["distance_km"] > 4500, "distance_km"] = np.nan
print(df["distance_km"].isna().sum())   # should now be 481
print(df.sort_values("freight_share", ascending=False)
      [["total_price", "total_freight", "freight_share", "category"]].head(10))
#3: installments min = 0. Installments means paying in parts, like 3 monthly payments
print((df["installments"] == 0).sum())
print(df.loc[df["installments"] == 0, ["total_paid", "installments"]])
df.loc[df["installments"] == 0, "installments"] = np.nan #improvement
#4: delivery_days min = 0. That means the order was delivered the same day it was bought.
print((df["delivery_days"] == 0).sum()) # here one stuff was bought and delived on the same day. so we are testing by using the data 
# as carriers such as amazon and doordash they do that 
same_day = df[df["delivery_days"] == 0]
print(len(same_day))
print(same_day["distance_km"].describe())
print(df["distance_km"].median())   # compare with all orders
df.to_parquet("data/order_features_clean.parquet", index=False) #saving the clean data 
