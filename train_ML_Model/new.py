import pandas as pd


splits = {'train': 'data/train-00000-of-00001.parquet', 'validation': 'data/validation-00000-of-00001.parquet', 'test': 'data/test-00000-of-00001.parquet'}
df = pd.read_parquet("hf://datasets/sentence-transformers/stsb/" + splits["train"])
print('Printing Hugging Face data')
print(df.head())
print(df.shape)
print(df.columns)