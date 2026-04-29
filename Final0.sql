-- MySQL dump 10.13  Distrib 9.6.0, for macos15 (arm64)
--
-- Host: localhost    Database: DisCO_v1
-- ------------------------------------------------------
-- Server version	9.6.0

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;
SET @MYSQLDUMP_TEMP_LOG_BIN = @@SESSION.SQL_LOG_BIN;
SET @@SESSION.SQL_LOG_BIN= 0;

--
-- GTID state at the beginning of the backup 
--

SET @@GLOBAL.GTID_PURGED=/*!80000 '+'*/ 'ddccdff2-f8ec-11f0-af70-a321bc4b4575:1-517';

--
-- Table structure for table `ADD/DROP`
--

DROP TABLE IF EXISTS `ADD/DROP`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ADD/DROP` (
  `AdminID` int NOT NULL,
  `TripID` int NOT NULL,
  PRIMARY KEY (`AdminID`,`TripID`),
  KEY `TripID` (`TripID`),
  CONSTRAINT `add/drop_ibfk_1` FOREIGN KEY (`AdminID`) REFERENCES `User` (`ID`),
  CONSTRAINT `add/drop_ibfk_2` FOREIGN KEY (`TripID`) REFERENCES `TRIP` (`TripID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ADD/DROP`
--

LOCK TABLES `ADD/DROP` WRITE;
/*!40000 ALTER TABLE `ADD/DROP` DISABLE KEYS */;
INSERT INTO `ADD/DROP` VALUES (1,1),(3,2);
/*!40000 ALTER TABLE `ADD/DROP` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Badge`
--

DROP TABLE IF EXISTS `Badge`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Badge` (
  `BadgeID` int NOT NULL,
  `Name` varchar(255) DEFAULT NULL,
  `Description` text,
  PRIMARY KEY (`BadgeID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Badge`
--

LOCK TABLES `Badge` WRITE;
/*!40000 ALTER TABLE `Badge` DISABLE KEYS */;
INSERT INTO `Badge` VALUES (101,'Globetrotter','Visited more than 5 countries'),(102,'Early Bird','First 100 users of DisConnect'),(103,'Big Spender','Paid more than $1000 in trip expenses');
/*!40000 ALTER TABLE `Badge` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Destination`
--

DROP TABLE IF EXISTS `Destination`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Destination` (
  `DestinationID` int NOT NULL AUTO_INCREMENT,
  `Name` varchar(255) DEFAULT NULL,
  `Region` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`DestinationID`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Destination`
--

LOCK TABLES `Destination` WRITE;
/*!40000 ALTER TABLE `Destination` DISABLE KEYS */;
INSERT INTO `Destination` VALUES (1,'Paris','Europe'),(2,'Uluwatu','Asia'),(3,'Dhaka','Bangladesh'),(4,'Tokyo','Asia'),(5,'Rome','Europe'),(6,'New York','North America'),(7,'Cairo','Africa'),(8,'Sydney','Australia'),(9,'Rio de Janeiro','South America'),(10,'Reykjavik','Europe'),(11,'Bangkok','Asia');
/*!40000 ALTER TABLE `Destination` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Earns`
--

DROP TABLE IF EXISTS `Earns`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Earns` (
  `ID` int NOT NULL,
  `BadgeID` int NOT NULL,
  `TravelScore` int NOT NULL DEFAULT 0,
  PRIMARY KEY (`ID`,`BadgeID`),
  KEY `BadgeID` (`BadgeID`),
  CONSTRAINT `earns_ibfk_1` FOREIGN KEY (`ID`) REFERENCES `User` (`ID`),
  CONSTRAINT `earns_ibfk_2` FOREIGN KEY (`BadgeID`) REFERENCES `Badge` (`BadgeID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Earns`
--

LOCK TABLES `Earns` WRITE;
/*!40000 ALTER TABLE `Earns` DISABLE KEYS */;
INSERT INTO `Earns` VALUES (1,101,85),(1,102,100),(3,103,40),(5,101,3),(6,101,4),(9,101,11);
/*!40000 ALTER TABLE `Earns` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Group`
--

DROP TABLE IF EXISTS `Group`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Group` (
  `GroupID` int NOT NULL AUTO_INCREMENT,
  `GroupName` varchar(255) DEFAULT NULL,
  `MemberCount` int DEFAULT NULL,
  `GroupAdminID` int DEFAULT NULL,
  PRIMARY KEY (`GroupID`),
  KEY `fk_group_admin` (`GroupAdminID`),
  CONSTRAINT `fk_group_admin` FOREIGN KEY (`GroupAdminID`) REFERENCES `User` (`ID`)
) ENGINE=InnoDB AUTO_INCREMENT=51 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Group`
--

LOCK TABLES `Group` WRITE;
/*!40000 ALTER TABLE `Group` DISABLE KEYS */;
INSERT INTO `Group` VALUES (1,'Europe Explorers',2,1),(2,'Bali Beach Boys',2,2),(3,'Sokhina',0,1),(4,'1',0,3),(18,'Paris (Solo)',NULL,5),(19,'Uluwatu (Solo)',NULL,5),(20,'Tokyo (Solo)',NULL,5),(21,'New York (Solo)',NULL,5),(22,'Cairo (Solo)',NULL,5),(23,'Paris (Solo)',NULL,5),(24,'Tokyo (Solo)',NULL,5),(25,'Paris (Solo)',NULL,5),(28,'Dhaka (Solo)',NULL,9),(29,'Paris (Solo)',NULL,5),(36,'Uluwatu (Solo)',NULL,6),(37,'Dhaka (Solo)',NULL,6),(39,'Uluwatu (Solo)',NULL,6),(40,'Uluwatu (Solo)',NULL,9),(41,'Paris (Solo)',NULL,9),(44,'Uluwatu (Solo)',NULL,6),(47,'Trip to Paris',1,6),(49,'Trip to Paris',1,9);
/*!40000 ALTER TABLE `Group` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `GroupInvitation`
--

DROP TABLE IF EXISTS `GroupInvitation`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `GroupInvitation` (
  `InvitationID` int NOT NULL AUTO_INCREMENT,
  `GroupID` int NOT NULL,
  `SenderID` int NOT NULL,
  `ReceiverID` int NOT NULL,
  `Status` enum('Pending','Accepted','Declined') DEFAULT 'Pending',
  `CreatedAt` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`InvitationID`),
  KEY `GroupID` (`GroupID`),
  KEY `SenderID` (`SenderID`),
  KEY `ReceiverID` (`ReceiverID`),
  CONSTRAINT `groupinvitation_ibfk_1` FOREIGN KEY (`GroupID`) REFERENCES `Group` (`GroupID`),
  CONSTRAINT `groupinvitation_ibfk_2` FOREIGN KEY (`SenderID`) REFERENCES `User` (`ID`),
  CONSTRAINT `groupinvitation_ibfk_3` FOREIGN KEY (`ReceiverID`) REFERENCES `User` (`ID`)
) ENGINE=InnoDB AUTO_INCREMENT=31 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `GroupInvitation`
--

LOCK TABLES `GroupInvitation` WRITE;
/*!40000 ALTER TABLE `GroupInvitation` DISABLE KEYS */;
INSERT INTO `GroupInvitation` VALUES (1,1,5,1,'Pending','2026-04-25 15:28:42'),(3,2,5,2,'Pending','2026-04-25 16:13:36'),(9,2,9,2,'Pending','2026-04-26 19:19:27'),(11,1,9,1,'Pending','2026-04-26 19:22:15'),(19,41,6,9,'Accepted','2026-04-26 20:19:16'),(21,2,6,2,'Pending','2026-04-27 05:45:31'),(25,47,6,2,'Pending','2026-04-28 06:55:57'),(27,49,9,2,'Pending','2026-04-28 07:03:30'),(29,49,9,6,'Accepted','2026-04-28 07:03:51'),(30,47,6,9,'Accepted','2026-04-28 07:04:17');
/*!40000 ALTER TABLE `GroupInvitation` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `GroupMember`
--

DROP TABLE IF EXISTS `GroupMember`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `GroupMember` (
  `UserID` int NOT NULL,
  `GroupID` int NOT NULL,
  `Paid_amount` decimal(10,2) DEFAULT NULL,
  `Role` enum('Admin','Member') DEFAULT 'Member',
  PRIMARY KEY (`UserID`,`GroupID`),
  KEY `GroupID` (`GroupID`),
  CONSTRAINT `groupmember_ibfk_1` FOREIGN KEY (`UserID`) REFERENCES `User` (`ID`),
  CONSTRAINT `groupmember_ibfk_2` FOREIGN KEY (`GroupID`) REFERENCES `Group` (`GroupID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `GroupMember`
--

LOCK TABLES `GroupMember` WRITE;
/*!40000 ALTER TABLE `GroupMember` DISABLE KEYS */;
INSERT INTO `GroupMember` VALUES (1,1,500.50,'Member'),(2,1,450.00,'Member'),(3,2,300.75,'Member'),(4,2,300.75,'Member'),(5,49,0.00,'Member'),(6,47,0.00,'Admin'),(6,49,0.00,'Member'),(9,41,0.00,'Member'),(9,47,0.00,'Member'),(9,49,0.00,'Admin');
/*!40000 ALTER TABLE `GroupMember` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `TravelRecord`
--

DROP TABLE IF EXISTS `TravelRecord`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `TravelRecord` (
  `RecordID` int NOT NULL AUTO_INCREMENT,
  `Description` text,
  `TimeStamp` datetime DEFAULT NULL,
  `UserID` int DEFAULT NULL,
  `DestinationID` int DEFAULT NULL,
  PRIMARY KEY (`RecordID`),
  KEY `UserID` (`UserID`),
  KEY `fk_travel_destination` (`DestinationID`),
  CONSTRAINT `fk_travel_destination` FOREIGN KEY (`DestinationID`) REFERENCES `Destination` (`DestinationID`),
  CONSTRAINT `travelrecord_ibfk_1` FOREIGN KEY (`UserID`) REFERENCES `User` (`ID`)
) ENGINE=InnoDB AUTO_INCREMENT=519 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `TravelRecord`
--

LOCK TABLES `TravelRecord` WRITE;
/*!40000 ALTER TABLE `TravelRecord` DISABLE KEYS */;
INSERT INTO `TravelRecord` VALUES (501,'Summer backpacking through France','2026-04-20 10:00:00',1,1),(502,'Solo trip to Bali temples','2026-04-21 14:30:00',3,2),(503,'The street food in Old Dhaka is incredible. The biryani is a must-try!','2026-04-22 18:45:00',1,3),(504,'Caught a beautiful sunset at the Eiffel Tower. Crowded but worth it.','2026-04-23 20:15:00',3,1),(505,'Surfing was great today. The waves at Uluwatu are unmatched.','2026-04-24 09:30:00',1,2),(506,'Exploring Ahsan Manzil was like stepping back in time.','2026-04-24 11:00:00',3,3),(507,'Found a quiet cafe near the Louvre to just sit and people-watch all afternoon.','2026-04-24 14:00:00',1,1),(508,'It was good','2026-04-27 00:42:21',5,1),(509,'Best journey ever','2026-04-27 01:45:29',6,2),(510,'Moyla oonnnek','2026-04-27 01:53:02',6,3),(511,'best','2026-04-27 02:02:19',6,2),(512,'best one','2026-04-27 02:03:22',9,2),(513,'good','2026-04-27 02:14:37',9,1),(514,'onnek pani shathe gorom','2026-04-27 11:47:25',6,2),(515,'Khaite pari nai','2026-04-28 12:57:58',9,1),(516,'its good','2026-04-28 13:02:45',9,1),(517,'it was biigg','2026-04-28 13:08:59',9,1),(518,'shheeiii','2026-04-28 13:09:50',9,1);
/*!40000 ALTER TABLE `TravelRecord` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `TRIP`
--

DROP TABLE IF EXISTS `TRIP`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `TRIP` (
  `TripID` int NOT NULL,
  `Status` varchar(50) DEFAULT NULL,
  `Arival` date DEFAULT NULL,
  `Estimated_cost` decimal(10,2) DEFAULT NULL,
  `Total_expences` decimal(10,2) DEFAULT NULL,
  `RecordID` int DEFAULT NULL,
  `GroupID` int DEFAULT NULL,
  PRIMARY KEY (`TripID`),
  KEY `GroupID` (`GroupID`),
  KEY `trip_ibfk_1` (`RecordID`),
  CONSTRAINT `trip_ibfk_1` FOREIGN KEY (`RecordID`) REFERENCES `TravelRecord` (`RecordID`),
  CONSTRAINT `trip_ibfk_2` FOREIGN KEY (`GroupID`) REFERENCES `Group` (`GroupID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `TRIP`
--

LOCK TABLES `TRIP` WRITE;
/*!40000 ALTER TABLE `TRIP` DISABLE KEYS */;
INSERT INTO `TRIP` VALUES (1,'Planned','2026-06-15',2500.00,0.00,501,1),(2,'Completed','2026-03-10',1200.00,1150.40,502,2),(3,'Completed','2026-04-25',0.00,0.00,NULL,18),(4,'Completed','2026-04-25',0.00,0.00,NULL,19),(5,'Completed','2026-04-25',0.00,0.00,NULL,20),(6,'Completed','2026-04-25',0.00,0.00,NULL,21),(7,'Completed','2026-04-25',0.00,0.00,NULL,22),(8,'Completed','2026-04-25',0.00,0.00,NULL,23),(9,'Completed','2026-04-25',0.00,0.00,NULL,24),(10,'Completed','2026-04-25',0.00,0.00,NULL,25),(11,'Completed','2026-04-26',0.00,0.00,NULL,28),(12,'Completed','2026-04-27',0.00,0.00,508,29),(13,'Completed','2026-04-27',0.00,0.00,509,36),(14,'Completed','2026-04-27',0.00,0.00,510,37),(15,'Completed','2026-04-27',0.00,0.00,511,39),(16,'Completed','2026-04-27',0.00,0.00,512,40),(17,'Completed','2026-04-27',0.00,0.00,513,41),(18,'Completed','2026-04-27',0.00,0.00,514,44),(19,'Completed','2026-04-28',0.00,0.00,515,41),(20,'Completed','2026-04-28',0.00,0.00,516,41),(21,'Completed','2026-04-28',0.00,0.00,517,41),(22,'Completed','2026-04-28',0.00,0.00,518,41);
/*!40000 ALTER TABLE `TRIP` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `User`
--

DROP TABLE IF EXISTS `User`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `User` (
  `ID` int NOT NULL AUTO_INCREMENT,
  `Gender` varchar(50) DEFAULT NULL,
  `Email` varchar(255) DEFAULT NULL,
  `PhoneNumber` varchar(50) DEFAULT NULL,
  `ISAdmin` tinyint(1) DEFAULT NULL,
  `hashed_password` varchar(255) DEFAULT NULL,
  `Username` varchar(255) DEFAULT NULL,
  `IsGroupAdmin` smallint DEFAULT '0',
  PRIMARY KEY (`ID`),
  UNIQUE KEY `Email` (`Email`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `User`
--

LOCK TABLES `User` WRITE;
/*!40000 ALTER TABLE `User` DISABLE KEYS */;
INSERT INTO `User` VALUES (1,'Male','rakib@email.com','01711122233',1,'$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36KQsq6f0nI99YmJg9C.t22','Rakib',1),(2,'Female','sadia@email.com','01811122233',0,'$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36KQsq6f0nI99YmJg9C.t22','Sadia',1),(3,'Male','fahim@email.com','01911122233',0,'$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36KQsq6f0nI99YmJg9C.t22','Fahim',1),(4,'Female','nusrat@email.com','01611122233',0,'$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36KQsq6f0nI99YmJg9C.t22','Nusrat',0),(5,'Bi','admin@gmail.com','01800000',1,'$2b$12$4DftY1oSVB965q6UQc4f6.K0Fj0hUg5LCAMEyPvmrfPTVVPtQu0kq','admin',0),(6,'Bi','Hriddo@gmail.com','018000001',1,'$2b$12$3gbgmLXvNklfFj9dBgkN2.1jv2YtOHsgPYRtIe7jT2S90bnoUIP.G','admin1',1),(7,'male','usr@gmail.com','-567',0,'$2b$12$0kYhEdWNNUzwo5B2Oajn0.rQOP1xFUAWhmZCA33GxY/mZUrO7AzDK','usr',0),(8,'Male','hriddozawad@gmail.com','01867017046',0,'$2b$12$9a6JamwvEbN0FNuKDmwUKOuEnLxtTlBV6QiHbNU89yM2wu3c53JgS','_hriddo_',0),(9,'male','zawad@gmail.com','01867017046',0,'$2b$12$FyiGQDepqVA5G5V0r1iYGuct/3LTYqTGD7ktx5FfgN7pjlCPipVum','zawad',0),(10,'Male','zawad.ishmam.hriddo@g.bracu.ac.bd','01867017046',0,'$2b$12$nS3DDiVzeang5tZEuKNP6eqAYAOUI0Hj7F2ERjRN7aLY1jM98XCOC','hriddo1',0);
/*!40000 ALTER TABLE `User` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `WishdFor`
--

DROP TABLE IF EXISTS `WishdFor`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `WishdFor` (
  `UserID` int NOT NULL,
  `DestinationID` int NOT NULL,
  `PreferredStartDate` date DEFAULT NULL,
  `PreferredEndDate` date DEFAULT NULL,
  PRIMARY KEY (`UserID`,`DestinationID`),
  KEY `wishdfor_ibfk_2` (`DestinationID`),
  CONSTRAINT `wishdfor_ibfk_1` FOREIGN KEY (`UserID`) REFERENCES `User` (`ID`),
  CONSTRAINT `wishdfor_ibfk_2` FOREIGN KEY (`DestinationID`) REFERENCES `Destination` (`DestinationID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `WishdFor`
--

LOCK TABLES `WishdFor` WRITE;
/*!40000 ALTER TABLE `WishdFor` DISABLE KEYS */;
INSERT INTO `WishdFor` VALUES (1,2,NULL,NULL),(2,1,NULL,NULL),(5,1,'2026-04-20','2026-04-30'),(5,2,'2026-04-20','2026-04-30'),(5,3,'2026-04-20','2026-04-30'),(6,1,'2026-04-20','2026-04-24');
/*!40000 ALTER TABLE `WishdFor` ENABLE KEYS */;
UNLOCK TABLES;
SET @@SESSION.SQL_LOG_BIN = @MYSQLDUMP_TEMP_LOG_BIN;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-04-28 13:11:56
