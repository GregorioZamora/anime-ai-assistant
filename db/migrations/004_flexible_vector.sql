-- Sin tamaño fijo: cada modelo de embeddings usa vectores distintos
ALTER TABLE chunks ALTER COLUMN embedding TYPE vector;
