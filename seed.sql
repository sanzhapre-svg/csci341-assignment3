-- Seed data (fictional). Explicit IDs are used; sequences are re-synchronised at the end.
INSERT INTO app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES
 (1,'Amina','Aminova','amina.aminova@example.com','Nazarbayev University','Kazakhstan','+77011111111'),
 (2,'Arman','Armanov','arman.armanov@example.com','Astana IT University','Kazakhstan','+77770000000'),
 (3,'Dana','Serikova','dana.serikova@example.com','KBTU','Kazakhstan','+77012223344'),
 (4,'Timur','Bekov','timur.bekov@example.com','Satbayev University','Kazakhstan','+77013334455'),
 (5,'Aigerim','Nurova','aigerim.nurova@example.com','TU Berlin','Germany','+4915112345678'),
 (6,'Marat','Omarov','marat.omarov@example.com','Nazarbayev University','Kazakhstan','+77014445566'),
 (7,'Laura','Chen','laura.chen@example.com','ETH Zurich','Switzerland','+41791234567'),
 (8,'John','Smith','john.smith@example.com','MIT','USA','+16175550100'),
 (9,'Elena','Petrova','elena.petrova@example.com','HSE University','Russia','+79161234567'),
 (10,'Nursultan','Abenov','nursultan.abenov@example.com','Astana IT University','Kazakhstan','+77015556677'),
 (11,'Maria','Garcia','maria.garcia@example.com','University of Barcelona','Spain','+34600123456'),
 (12,'Kenji','Tanaka','kenji.tanaka@example.com','University of Tokyo','Japan','+81312345678');

INSERT INTO author (author_id, orcid) VALUES
 (1,'0000-0001-1111-1111'),(2,NULL),(3,'0000-0002-2222-2222'),(4,NULL),
 (6,'0000-0003-3333-333X'),(9,NULL),(10,'0000-0004-4444-4444'),(11,NULL);
INSERT INTO author_research_area (author_id, area_label) VALUES
 (1,'Databases'),(1,'Data Mining'),(2,'Databases'),(3,'Machine Learning'),(4,'Databases'),
 (6,'Machine Learning'),(9,'Recommender Systems'),(10,'Distributed Systems'),(11,'Machine Learning'),(11,'NLP');

INSERT INTO reviewer (reviewer_id, years_experience) VALUES
 (2,5),(5,2),(6,8),(7,4),(8,1),(10,3),(12,6);
INSERT INTO reviewer_expertise (reviewer_id, area_label) VALUES
 (2,'Databases'),(5,'Databases'),(5,'Machine Learning'),(6,'Databases'),(6,'Machine Learning'),
 (7,'Databases'),(8,'Ethics'),(10,'Databases'),(12,'Machine Learning');

INSERT INTO conference (conference_id, name, acronym, description, city, country, start_date, end_date, submission_deadline, review_deadline) VALUES
 (1,'International Conference on Data Systems 2026','ICDS 2026','Data management and systems research.','Astana','Kazakhstan','2026-12-10','2026-12-12','2026-09-01','2026-10-15'),
 (2,'European Conference on Machine Learning 2027','ECML 2027','Machine learning research.','Berlin','Germany','2027-03-15','2027-03-17','2026-11-01','2027-01-20'),
 (3,'Symposium on Data Ethics 2027','SDE 2027','Ethics in data science.','Almaty','Kazakhstan','2027-05-20','2027-05-21','2027-02-01','2027-03-10');
INSERT INTO conference_host (conference_id, host_name) VALUES
 (1,'Nazarbayev University'),(1,'Astana IT University'),(2,'TU Berlin'),(3,'KBTU');
INSERT INTO conference_reviewer (conference_id, reviewer_id) VALUES
 (1,2),(1,5),(1,6),(1,7),(1,10),(2,5),(2,6),(2,7),(2,12),(3,8),(3,12);

INSERT INTO track (track_id, conference_id, name, description, research_area, coordinator_id) VALUES
 (1,1,'Data Management','Database systems and engines.','Databases',2),
 (2,1,'ML Applications','Applied machine learning.','Machine Learning',6),
 (3,2,'Deep Learning','Neural network methods.','Machine Learning',5),
 (4,2,'Theory','Learning theory (no papers yet).','Machine Learning',7),
 (5,3,'Ethics in Data','Responsible data use.','Ethics',12);

INSERT INTO conference_session (session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id) VALUES
 (1,1,'Database Systems I','2026-12-10','09:00','10:30','A101',2),
 (2,1,'ML Applications','2026-12-10','11:00','12:30','A102',6),
 (3,1,'Open Discussion (empty)','2026-12-11','14:00','15:30','B201',7),
 (4,2,'Deep Learning Session','2027-03-15','10:00','11:30','Hall 1',5),
 (5,2,'Closing Session (empty)','2027-03-17','16:00','17:00','Hall 1',12);

INSERT INTO paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES
 (1,1,'Query Optimization with Learned Models','We apply machine learning to estimate cardinalities in query optimizers.','2026-08-10','accepted',1),
 (2,1,'Indexing Structures for Time Series','A new index for large time series collections.','2026-08-12','accepted',1),
 (3,2,'Fraud Detection in Payments','Machine Learning models detect fraudulent card transactions.','2026-08-15','accepted',2),
 (4,2,'Federated Training at the Edge','Federated training of Machine learning models on edge devices.','2026-08-20','accepted',NULL),
 (5,3,'Transformers for Code','Transformer architectures for source code understanding.','2026-10-05','accepted',4),
 (6,3,'Sparse Attention Methods','Efficient sparse attention for long sequences.','2026-10-07','accepted',NULL),
 (7,1,'Graph Databases Benchmark','A benchmark suite for graph database engines.','2026-08-25','under review',NULL),
 (8,2,'Explainable Recommenders','Explaining recommendations to end users.','2026-08-28','rejected',NULL),
 (9,3,'Contrastive Learning Survey','A survey of contrastive representation learning.','2026-10-10','rejected',NULL),
 (10,1,'Blockchain Storage Layer','Using a blockchain as a storage layer.','2026-08-30','submitted',NULL),
 (11,1,'Data Lake Governance','Governance policies for data lakes.','2026-08-18','withdrawn',NULL),
 (12,2,'Neural Query Planning','Neural planners based on MACHINE LEARNING for joins.','2026-08-19','withdrawn',NULL),
 (13,3,'Scaling Laws Revisited','Revisiting empirical scaling laws.','2026-10-12','withdrawn',NULL);

INSERT INTO paper_keyword (paper_id, keyword) VALUES
 (1,'query optimization'),(1,'cardinality'),(2,'indexing'),(3,'fraud'),(4,'federated learning'),
 (5,'transformers'),(6,'attention'),(7,'graph databases'),(8,'recommenders'),(9,'contrastive learning'),
 (10,'blockchain'),(11,'data lake'),(11,'governance'),(12,'query planning'),(13,'scaling laws');

INSERT INTO paper_author (paper_id, author_id, author_position, is_corresponding) VALUES
 (1,3,1,TRUE),(1,4,2,FALSE),(2,4,1,TRUE),(3,9,1,TRUE),(3,1,2,FALSE),(4,10,1,TRUE),
 (5,11,1,TRUE),(5,6,2,FALSE),(6,3,1,TRUE),(7,2,1,TRUE),(7,10,2,FALSE),(8,9,1,TRUE),
 (9,11,1,TRUE),(10,1,1,TRUE),(10,4,2,FALSE),(11,1,1,TRUE),(11,3,2,FALSE),(12,1,1,TRUE),
 (13,3,1,TRUE),(13,1,2,FALSE);

INSERT INTO paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES
 (1,1,'uploads/p1_v1.pdf','2026-08-10 10:00:00',NULL),
 (1,2,'uploads/p1_v2.pdf','2026-08-20 11:30:00','Fixed experiments'),
 (1,3,'uploads/p1_v3.pdf','2026-09-02 09:15:00','Camera-ready'),
 (2,1,'uploads/p2_v1.pdf','2026-08-12 12:00:00',NULL),
 (3,1,'uploads/p3_v1.pdf','2026-08-15 13:00:00',NULL),
 (3,3,'uploads/p3_v3.pdf','2026-09-05 14:00:00','Revised after review (v2 withdrawn)'),
 (4,1,'uploads/p4_v1.pdf','2026-08-20 09:00:00',NULL),
 (5,1,'uploads/p5_v1.pdf','2026-10-05 09:00:00',NULL),
 (6,1,'uploads/p6_v1.pdf','2026-10-07 09:00:00',NULL),
 (7,1,'uploads/p7_v1.pdf','2026-08-25 09:00:00',NULL),
 (8,1,'uploads/p8_v1.pdf','2026-08-28 09:00:00',NULL),
 (9,1,'uploads/p9_v1.pdf','2026-10-10 09:00:00',NULL),
 (10,1,'uploads/p10_v1.pdf','2026-08-30 09:00:00',NULL),
 (11,1,'uploads/p11_v1.pdf','2026-08-18 09:00:00',NULL),
 (12,1,'uploads/p12_v1.pdf','2026-08-19 09:00:00',NULL),
 (13,1,'uploads/p13_v1.pdf','2026-10-12 09:00:00',NULL);

INSERT INTO review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES
 (1,1,2,4,'accept','Solid work.',NULL,'2026-10-01'),
 (2,1,5,5,'accept','Excellent.','Strong accept','2026-10-02'),
 (3,1,6,4,'accept','Good evaluation.',NULL,'2026-10-03'),
 (4,2,6,3,'accept','Fine, minor issues.',NULL,'2026-10-03'),
 (5,2,10,4,'accept','Clear contribution.',NULL,'2026-10-04'),
 (6,3,2,4,'accept','Practical.',NULL,'2026-10-05'),
 (7,3,7,5,'accept','Great results.',NULL,'2026-10-06'),
 (8,4,7,4,'accept','Interesting setting.',NULL,'2026-10-06'),
 (9,5,5,5,'accept','Very strong.',NULL,'2026-10-20'),
 (10,5,12,4,'accept','Well written.',NULL,'2026-10-21'),
 (11,6,5,4,'accept','Good idea.',NULL,'2026-10-22'),
 (12,7,6,3,'accept','Needs more baselines.',NULL,'2026-10-08'),
 (13,8,6,2,'reject','Weak evaluation.',NULL,'2026-10-09'),
 (14,9,7,1,'reject','Not a survey.','Out of scope','2026-10-25'),
 (15,12,7,2,'reject','Unclear method.',NULL,'2026-10-09');

-- re-synchronise identity sequences
SELECT setval(pg_get_serial_sequence('app_user','user_id'), (SELECT MAX(user_id) FROM app_user));
SELECT setval(pg_get_serial_sequence('conference','conference_id'), (SELECT MAX(conference_id) FROM conference));
SELECT setval(pg_get_serial_sequence('track','track_id'), (SELECT MAX(track_id) FROM track));
SELECT setval(pg_get_serial_sequence('conference_session','session_id'), (SELECT MAX(session_id) FROM conference_session));
SELECT setval(pg_get_serial_sequence('paper','paper_id'), (SELECT MAX(paper_id) FROM paper));
SELECT setval(pg_get_serial_sequence('review','review_id'), (SELECT MAX(review_id) FROM review));
