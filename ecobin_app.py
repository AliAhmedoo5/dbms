# ---------------------------------------------------------
# IMPORTING LIBRARIES
# ---------------------------------------------------------
# We import 'sqlite3' which is built into Python. It lets us talk to our SQL database!
import sqlite3

# We import 'os' to check if our database file already exists on the computer.
import os

# Define the name of our database file
DB_FILE = 'ecobin.db'

# ---------------------------------------------------------
# DATABASE INITIALIZATION FUNCTION
# ---------------------------------------------------------
# This function creates all of our tables (DDL) and inserts sample data (DML)
def initialize_db():
    
    # 1. Connect to the database. If 'ecobin.db' doesn't exist, Python will automatically create it for us.
    conn = sqlite3.connect(DB_FILE)
    
    # 2. Create a "cursor". A cursor is like a messenger that carries our SQL commands to the database.
    cursor = conn.cursor()

    # --- TABLE CREATION (Data Definition Language) ---
    
    # Create the 'Zones' table to represent different city areas
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Zones (
            Zone_ID INTEGER PRIMARY KEY, -- The unique ID for this zone
            Zone_Name TEXT,              -- The name of the zone (e.g., Downtown)
            City_Region TEXT             -- The larger region (e.g., Central)
        )
    ''')

    # Create the 'Smart_Bins' table. These are the trash cans that report how full they are.
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Smart_Bins (
            Bin_ID INTEGER PRIMARY KEY,  -- The unique ID for this specific bin
            Zone_ID INTEGER,             -- Which zone this bin is located in
            Waste_Type TEXT,             -- What goes inside: General, Recycling, or Compost
            Current_Fill_Level INTEGER,  -- A number from 0 to 100 showing how full it is
            FOREIGN KEY (Zone_ID) REFERENCES Zones(Zone_ID) -- Links to the Zones table
        )
    ''')

    # Create the 'Vehicles' table to keep track of our garbage trucks
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Vehicles (
            Vehicle_ID INTEGER PRIMARY KEY, -- The unique ID for the truck
            License_Plate TEXT,             -- The truck's license plate number
            Truck_Type TEXT                 -- e.g., Front Loader, Rear Loader
        )
    ''')

    # Create the 'Drivers' table to keep track of our employees
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Drivers (
            Driver_ID INTEGER PRIMARY KEY, -- Unique ID for the driver
            First_Name TEXT,               -- Driver's first name
            Last_Name TEXT,                -- Driver's last name
            Hire_Date TEXT                 -- The date they started working
        )
    ''')

    # Create the 'Routes' table. A route is a path a truck takes to collect trash.
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Routes (
            Route_ID INTEGER PRIMARY KEY, -- Unique ID for the route
            Zone_ID INTEGER,              -- Which zone this route covers
            Route_Status TEXT,            -- Active or Inactive
            FOREIGN KEY (Zone_ID) REFERENCES Zones(Zone_ID) -- Links to Zones table
        )
    ''')

    # Create the 'Route_Bins' table. This is a "junction table" to handle a Many-to-Many relationship.
    # A Route can have many Bins, and a Bin can belong to a Route.
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Route_Bins (
            Route_ID INTEGER,             -- Which route we are looking at
            Bin_ID INTEGER,               -- Which bin is on this route
            PRIMARY KEY (Route_ID, Bin_ID), -- The combination of Route and Bin must be unique
            FOREIGN KEY (Route_ID) REFERENCES Routes(Route_ID),
            FOREIGN KEY (Bin_ID) REFERENCES Smart_Bins(Bin_ID)
        )
    ''')

    # Create the 'Daily_Dispatches' table. This records every time a truck goes out to work.
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Daily_Dispatches (
            Dispatch_ID INTEGER PRIMARY KEY, -- Unique ID for this specific trip
            Route_ID INTEGER,                -- Which route they drove
            Vehicle_ID INTEGER,              -- Which truck was used
            Driver_ID INTEGER,               -- Who drove the truck
            Dispatch_Date TEXT,              -- When this trip happened
            Total_Waste_Collected INTEGER,   -- How much trash they picked up
            FOREIGN KEY (Route_ID) REFERENCES Routes(Route_ID),
            FOREIGN KEY (Vehicle_ID) REFERENCES Vehicles(Vehicle_ID),
            FOREIGN KEY (Driver_ID) REFERENCES Drivers(Driver_ID)
        )
    ''')

    # Create the 'Maintenance_Logs' table to track when trucks break down and get fixed
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Maintenance_Logs (
            Log_ID INTEGER PRIMARY KEY,      -- Unique ID for the repair job
            Vehicle_ID INTEGER,              -- Which truck was repaired
            Issue_Description TEXT,          -- What was broken
            Repair_Cost INTEGER,             -- How much it cost
            FOREIGN KEY (Vehicle_ID) REFERENCES Vehicles(Vehicle_ID)
        )
    ''')

    # --- INSERT SAMPLE DATA (Data Manipulation Language) ---
    
    # First, we check if the database is empty by counting how many Zones exist
    cursor.execute("SELECT COUNT(*) FROM Zones")
    
    # If the count is 0, it means the database is empty, so we insert our sample data
    if cursor.fetchone()[0] == 0:
        print("Initializing database with sample data...")
        
        # INSERT INTO Zones
        cursor.executemany("INSERT INTO Zones VALUES (?, ?, ?)", [
            (1, 'Downtown', 'Central'),
            (2, 'West End', 'West'),
            (3, 'Industrial Park', 'East')
        ])
        
        # INSERT INTO Smart_Bins
        # E.g. Bin 101 is in Zone 1, holds General waste, and is 95% full
        cursor.executemany("INSERT INTO Smart_Bins VALUES (?, ?, ?, ?)", [
            (101, 1, 'General', 95),
            (102, 1, 'Recycling', 40),
            (103, 2, 'Compost', 88),
            (104, 3, 'General', 100),
            (105, 3, 'Recycling', 20)
        ])
        
        # INSERT INTO Vehicles
        cursor.executemany("INSERT INTO Vehicles VALUES (?, ?, ?)", [
            (1, 'TRK-901', 'Front Loader'),
            (2, 'TRK-902', 'Rear Loader'),
            (3, 'TRK-903', 'Side Loader')
        ])
        
        # INSERT INTO Drivers
        cursor.executemany("INSERT INTO Drivers VALUES (?, ?, ?, ?)", [
            (1, 'John', 'Doe', '2020-03-15'),
            (2, 'Jane', 'Smith', '2022-08-10'),
            (3, 'Mike', 'Johnson', '2024-01-20')
        ])
        
        # INSERT INTO Routes
        cursor.executemany("INSERT INTO Routes VALUES (?, ?, ?)", [
            (1, 1, 'Active'),
            (2, 2, 'Inactive'),
            (3, 3, 'Active')
        ])

        # INSERT INTO Route_Bins (Connecting bins to routes)
        cursor.executemany("INSERT INTO Route_Bins VALUES (?, ?)", [
            (1, 101),
            (1, 102),
            (3, 104),
            (3, 105)
        ])
        
        # INSERT INTO Daily_Dispatches
        cursor.executemany("INSERT INTO Daily_Dispatches VALUES (?, ?, ?, ?, ?, ?)", [
            (1, 1, 1, 1, '2026-06-05', 9),
            (2, 3, 3, 3, '2026-06-05', 11),
            (3, 1, 2, 2, '2026-06-06', 7)
        ])
        
        # INSERT INTO Maintenance_Logs
        cursor.executemany("INSERT INTO Maintenance_Logs VALUES (?, ?, ?, ?)", [
            (1, 2, 'Replaced tire', 120),
            (2, 1, 'Oil change', 50)
        ])

        # We MUST COMMIT to save our changes permanently to the database file!
        conn.commit()
    
    # Return the connection so other scripts can use it
    return conn

# If someone runs this file directly, it will just create the database and close.
if __name__ == '__main__':
    conn = initialize_db()
    conn.close()
    print("EcoBin database successfully initialized.")
