-- MySQL dump 10.13  Distrib 9.6.0, for macos15 (arm64)
--
-- Host: localhost    Database: DisCo_v1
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

SET @@GLOBAL.GTID_PURGED=/*!80000 '+'*/ 'ddccdff2-f8ec-11f0-af70-a321bc4b4575:1-206';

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
  `DestinationID` int NOT NULL,
  `Name` varchar(255) DEFAULT NULL,
  `Region` varchar(255) DEFAULT NULL,
  `RecordID` int DEFAULT NULL,
  PRIMARY KEY (`DestinationID`),
  KEY `RecordID` (`RecordID`),
  CONSTRAINT `destination_ibfk_1` FOREIGN KEY (`RecordID`) REFERENCES `TravelRecord` (`RecordID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Destination`
--

LOCK TABLES `Destination` WRITE;
/*!40000 ALTER TABLE `Destination` DISABLE KEYS */;
INSERT INTO `Destination` VALUES (1,'Paris','Europe',501),(2,'Uluwatu','Asia',502);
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
  `TravelScore` int DEFAULT NULL,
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
INSERT INTO `Earns` VALUES (1,101,85),(1,102,100),(3,103,40);
/*!40000 ALTER TABLE `Earns` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Group`
--

DROP TABLE IF EXISTS `Group`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Group` (
  `GroupID` int NOT NULL,
  `GroupName` varchar(255) DEFAULT NULL,
  `MemberCount` int DEFAULT NULL,
  PRIMARY KEY (`GroupID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Group`
--

LOCK TABLES `Group` WRITE;
/*!40000 ALTER TABLE `Group` DISABLE KEYS */;
INSERT INTO `Group` VALUES (1,'Europe Explorers',2),(2,'Bali Beach Boys',2);
/*!40000 ALTER TABLE `Group` ENABLE KEYS */;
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
INSERT INTO `GroupMember` VALUES (1,1,500.50),(2,1,450.00),(3,2,300.75),(4,2,300.75);
/*!40000 ALTER TABLE `GroupMember` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `TravelRecord`
--

DROP TABLE IF EXISTS `TravelRecord`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `TravelRecord` (
  `RecordID` int NOT NULL,
  `Description` text,
  `TimeStamp` datetime DEFAULT NULL,
  `UserID` int DEFAULT NULL,
  PRIMARY KEY (`RecordID`),
  KEY `UserID` (`UserID`),
  CONSTRAINT `travelrecord_ibfk_1` FOREIGN KEY (`UserID`) REFERENCES `User` (`ID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `TravelRecord`
--

LOCK TABLES `TravelRecord` WRITE;
/*!40000 ALTER TABLE `TravelRecord` DISABLE KEYS */;
INSERT INTO `TravelRecord` VALUES (501,'Summer backpacking through France','2026-04-20 10:00:00',1),(502,'Solo trip to Bali temples','2026-04-21 14:30:00',3);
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
  KEY `RecordID` (`RecordID`),
  KEY `GroupID` (`GroupID`),
  CONSTRAINT `trip_ibfk_1` FOREIGN KEY (`RecordID`) REFERENCES `TravelRecord` (`RecordID`),
  CONSTRAINT `trip_ibfk_2` FOREIGN KEY (`GroupID`) REFERENCES `Group` (`GroupID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `TRIP`
--

LOCK TABLES `TRIP` WRITE;
/*!40000 ALTER TABLE `TRIP` DISABLE KEYS */;
INSERT INTO `TRIP` VALUES (1,'Planned','2026-06-15',2500.00,0.00,501,1),(2,'Completed','2026-03-10',1200.00,1150.40,502,2);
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
  PRIMARY KEY (`ID`),
  UNIQUE KEY `Email` (`Email`)
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `User`
--

LOCK TABLES `User` WRITE;
/*!40000 ALTER TABLE `User` DISABLE KEYS */;
INSERT INTO `User` VALUES (1,'Male','rakib@email.com','01711122233',1,'$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36KQsq6f0nI99YmJg9C.t22','Rakib'),(2,'Female','sadia@email.com','01811122233',0,'$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36KQsq6f0nI99YmJg9C.t22','Sadia'),(3,'Male','fahim@email.com','01911122233',0,'$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36KQsq6f0nI99YmJg9C.t22','Fahim'),(4,'Female','nusrat@email.com','01611122233',0,'$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36KQsq6f0nI99YmJg9C.t22','Nusrat'),(5,'Bi','admin@gmail.com','01800000',0,'$2b$12$bwk15mepki.wxww1dYAdGey3vwRxoYVaFK1ghYmIAjRXUOS4VHRhm','admin'),(6,'Bi','Hriddo@gmail.com','018000001',1,'$2b$12$3gbgmLXvNklfFj9dBgkN2.1jv2YtOHsgPYRtIe7jT2S90bnoUIP.G','admin1');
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
  PRIMARY KEY (`UserID`,`DestinationID`),
  KEY `DestinationID` (`DestinationID`),
  CONSTRAINT `wishdfor_ibfk_1` FOREIGN KEY (`UserID`) REFERENCES `User` (`ID`),
  CONSTRAINT `wishdfor_ibfk_2` FOREIGN KEY (`DestinationID`) REFERENCES `Destination` (`DestinationID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `WishdFor`
--

LOCK TABLES `WishdFor` WRITE;
/*!40000 ALTER TABLE `WishdFor` DISABLE KEYS */;
INSERT INTO `WishdFor` VALUES (2,1),(1,2);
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

-- Dump completed on 2026-04-21  0:01:44
