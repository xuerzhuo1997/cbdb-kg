CBDB core graph for KnowledgeGraphEmbedding (TransE, RotatE, ComplEx, DistMult, pRotatE).

Source: data/kg_core/triples.csv
Entity token: CBDB id. The same display name is not merged.
Relation token: the 12 relation names. label and year are not part of the triple.
Duplicate (head, relation, tail) rows are collapsed. head == tail is dropped.
Raw rows: 19651. Unique triples: 19651. Collapsed duplicates: 0. Skipped head==tail or blank: 0.

Split seed: 20261107.
About 10 percent valid and 10 percent test inside each relation.
A triple stays in train when that is the only way for its entity or relation to be seen in train.
Valid and test are therefore transductive: every entity and relation in them also occurs in train.

train 16001
valid 1832
test 1818

relation	train	valid	test
籍贯	916	114	114
任职	3380	422	422
师从	493	62	62
同僚	40	5	5
交往	4668	583	583
参与	1107	138	138
创作	1463	14	0
隶属于	1109	139	139
发生于	2	1	1
属于	1557	195	195
活跃于	998	125	125
亲属	268	34	34

Files read by codes/run.py:
  entities.dict     index, TAB, entity id
  relations.dict    index, TAB, relation
  train.txt valid.txt test.txt    head, TAB, relation, TAB, tail
entity_labels.tsv is a name lookup. The trainer does not read it.

From E:\KnowledgeGraphEmbedding-master :

python -u codes\run.py --do_train --do_valid --do_test --data_path data\cbdb --model TransE -n 128 -b 512 -d 200 -g 12.0 -adv -lr 0.0001 --max_steps 30000 --valid_steps 5000 -save models\TransE_cbdb --test_batch_size 16

python -u codes\run.py --do_train --do_valid --do_test --data_path data\cbdb --model RotatE -de -n 128 -b 512 -d 200 -g 12.0 -a 1.0 -adv -lr 0.0001 --max_steps 30000 --valid_steps 5000 -save models\RotatE_cbdb --test_batch_size 16
