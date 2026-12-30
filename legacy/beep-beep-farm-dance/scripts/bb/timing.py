"""Beat map measured from 'Beep Beep Farmbeat.mp3' (138.0 BPM, constant). Every lyric/animation cue is a beat index."""
FPS=30; BPM=138.0; T0=0.0255; B=60/BPM; DUR=150.05; NFRAMES=4502
def b2t(b): return T0+b*B
def t2b(t): return (t-T0)/B
def f2b(f): return t2b(f/FPS)
# (beat, word) as heard; used for mouth sync and cue events
LYRICS=[(0,'hey'),(2,'hey'),(4,'what'),(5,'do you'),(6,'see'),(8,'a dancing'),(10,'bus'),(12,'come dance'),(13,'with'),(14,'me'),
(16,'beep'),(18,'beep'),(20,'honk'),(21,'your'),(22,'horn'),(23.5,"we're"),(24,'going'),(25,'to the'),(26,'farm'),(27,'this'),(28,'morn'),
(31.3,'*'),(32,'roll'),(34,'roll'),(36,'roll'),(37,"let's"),(38,'go'),(40,'wiggle'),(42,'wiggle'),(44,'to'),(45,'and'),(46,'fro'),
(48,'beep'),(49,'bitty'),(50,'beep'),(51,'and a'),(52,'toot'),(53,'toot'),(54,'toot'),(55,'every'),(56,'body'),(57,'jump'),(58,'in'),(59,'your'),(60,'boots'),
(64,'roll'),(65,'roll'),(66,'roll'),(67,'happy'),(68,'friends'),(69,'are by'),(70,'our side'),(72,'clap your'),(73,'hands'),(74,'stomp your'),(75,'feet'),
(76,'clap'),(77,'stomp your'),(78,'feet'),(80,'farmyard'),(82,'party'),(84,'what a'),(85,'treat'),(88,'moo'),(89,'moo'),(90,'moo'),
(92,"who's"),(93,'that'),(94,'there'),(96,'little'),(97,'cow with'),(98,'curly'),(99,'hair'),(102,'moo'),(104,'moo'),(105,'moo'),(106,'moo'),(108,'sing'),(109,'a'),(110,'long'),
(112,"let's all"),(113,'join the'),(114,'moo'),(115,'moo'),(116,'song'),(120,'go'),(122,'go'),(132.5,'one'),(133.5,'two'),(134.3,'three'),(135,'four'),
(136,'roll'),(138,'roll'),(140,'roll'),(141,"let's"),(142,'go'),(144,'wiggle'),(146,'wiggle'),(148,'to'),(149,'and'),(150,'fro'),(152,'beep'),(153,'bitty'),(154,'beep'),(155,'and a'),
(156,'toot'),(157,'toot'),(158,'toot'),(159,'every'),(160,'body'),(161,'jump'),(162,'in'),(163,'your'),(164,'boots'),
(168,'quack'),(169,'quack'),(170,'quack'),(172,'splash'),(173,'splash'),(174,'splash'),(176,'little'),(177,'ducks go'),(178,'dash'),(179,'dash'),(180,'dash'),(181,'quack'),(182,'quack'),
(184,'waddle'),(186,'left'),(187,'and'),(188,'waddle'),(190,'right'),(191,'yellow'),(192,'duckies'),(194,'water'),(196,'sight'),
(216,'baa'),(217,'baa'),(218,'baa'),(220,'fluffy'),(222,'white'),(224,'jumping'),(225,'in the'),(226,'sunshine'),(228,'bright'),(229,'baa'),(230,'baa'),(232,'baa'),(233,'baa'),(234,'baa'),
(236,'one'),(237,'two'),(238,'three'),(240,'come and'),(241,'dance'),(242,'along'),(243,'with'),(244,'me'),(248,'stop'),(250,'stop'),(252,'every'),(253,'body'),(254,'freeze'),
(256,'shake your'),(258,'hands'),(259,'like'),(260,'buzzing'),(262,'bees'),(264,'one'),(265,'two'),(266,'three'),(267,'now'),(268,'turn a'),(270,'round'),(272,'jump'),(273,'up'),(274,'high'),(275,'and'),
(276,'touch'),(277,'the'),(278,'ground'),(292,'roll'),(293,'roll'),(294,'roll'),(295,"let's"),(296,'go'),(298,'wiggle'),(299,'and'),(300,'fro'),(301,'beepitty'),(302,'beep'),(303,'and a'),(304,'toot'),(305,'toot'),
(306,'every'),(307,'body'),(308,'jump'),(309,'in your'),(310,'boots'),(312,'clap'),(313,'clap'),(314,'clap'),(316,'stomp'),(317,'stomp'),(318,'stomp'),
(320,'dance'),(321,'until'),(322,'we'),(323,'have'),(324,'to'),(325,'stop'),(328,'beep'),(329,'beep'),(330,'beep'),(330.7,'hip'),(331,'hip'),(331.5,'hoo'),(332,'ray'),(333,"let's go"),(334,'back'),(335.5,'another'),(337,'day'),(338,'beep')]
