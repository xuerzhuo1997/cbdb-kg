CBDB core graph for SimKGC.
Triple split reused from data/kge/cbdb (same train/valid/test).
Entity token remains the CBDB id; entity/entity_desc provide Chinese text for BERT.
entity_desc = entity type plus up to 8 train neighborhood facts.

train 16001
valid 1832
test 1818
entities 6683
relations 12

Ready files for SimKGC:
  train.txt.json valid.txt.json test.txt.json entities.json relations.json

Train example:
OUTPUT_DIR=./checkpoint/cbdb bash scripts/train_cbdb.sh
