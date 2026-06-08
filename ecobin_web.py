# ---------------------------------------------------------
# IMPORTING LIBRARIES
# ---------------------------------------------------------
import http.server       # Used to create a web server
import socketserver      # Used to listen for connections on a specific port
import sqlite3           # Used to talk to our SQL database
import json              # Used to format data so JavaScript can read it
from urllib.parse import urlparse, parse_qs # Used to read URL parameters (like ?type=bins)
import os                # Used to check if files exist on the computer
import ecobin_app        # This imports our database setup script!

# Define the port number. The website will be at http://localhost:8000
PORT = 8000
DB_FILE = 'ecobin.db'

# ---------------------------------------------------------
# THE WEB SERVER LOGIC
# ---------------------------------------------------------
# This class handles all the requests (GET and POST) from the web browser
class MyHandler(http.server.SimpleHTTPRequestHandler):
    
    # ==========================================
    # GET REQUESTS (Reading Data)
    # ==========================================
    def do_GET(self):
        # We parse the URL to see what the browser is asking for
        parsed_path = urlparse(self.path)
        
        # 1. SERVE THE HTML FILE
        # If the browser goes to "/", we send them the 'index.html' file
        if parsed_path.path == '/':
            self.send_response(200) # 200 means "OK"
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            with open('index.html', 'rb') as f:
                self.wfile.write(f.read()) # Send the HTML file contents
            return
            
        # 2. OUR SQL API (Application Programming Interface)
        # When Javascript asks for '/api/query', we run SQL commands and send back data
        elif parsed_path.path == '/api/query':
            # Find out which query the user clicked (e.g., ?type=bins)
            query_type = parse_qs(parsed_path.query).get('type', [''])[0]
            
            # Connect to the database
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            
            # Prepare an empty SQL string
            sql = ""
            
            # --- READ / SELECT OPERATIONS ---
            # If the user clicked "View All Bins", run a basic SELECT query
            if query_type == 'bins':
                sql = "SELECT * FROM Smart_Bins"
                
            # --- JOIN OPERATION ---
            # Connects Bins with Zones so we can see the actual Zone Name instead of just an ID
            elif query_type == 'join':
                sql = "SELECT Smart_Bins.Bin_ID, Zones.Zone_Name, Smart_Bins.Waste_Type FROM Smart_Bins JOIN Zones ON Smart_Bins.Zone_ID = Zones.Zone_ID"
                
            # --- SUBQUERY OPERATION ---
            # Finds bins but uses a nested query to look up the ID for "Downtown" dynamically
            elif query_type == 'subquery':
                sql = "SELECT Bin_ID, Waste_Type, Current_Fill_Level FROM Smart_Bins WHERE Zone_ID = (SELECT Zone_ID FROM Zones WHERE Zone_Name = 'Downtown')"
                
            # --- AGGREGATE OPERATION ---
            # Uses COUNT and GROUP BY to show how many bins exist for each waste type
            elif query_type == 'aggregate':
                sql = "SELECT Waste_Type, COUNT(Bin_ID) AS Total_Bins FROM Smart_Bins GROUP BY Waste_Type"
                
            # Just another basic READ query to get all drivers
            elif query_type == 'drivers':
                sql = "SELECT * FROM Drivers"
                
            # If the query type is unknown, send an Error 400 (Bad Request)
            else:
                self.send_error(400, "Bad Request")
                return

            # Execute the SQL command we selected above
            cursor.execute(sql)
            
            # Fetch all the results from the database
            rows = cursor.fetchall()
            
            # Get the names of the columns (e.g. "Bin_ID", "Waste_Type")
            col_names = [description[0] for description in cursor.description]
            
            # We are done with the database for now, so close the connection
            conn.close()

            # Format the data nicely so Javascript can understand it
            data = {
                "columns": col_names,
                "rows": rows,
                "type": query_type
            }
            
            # Send the JSON data back to the browser
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())
            return
            
        else:
            # If they ask for anything else, try to find it using the default handler
            super().do_GET()


    # ==========================================
    # POST REQUESTS (Writing/Deleting Data)
    # ==========================================
    def do_POST(self):
        parsed_path = urlparse(self.path)
        
        # Read the data that Javascript sent us from the HTML forms
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        # --- UPDATE OPERATION ---
        # When the user clicks the "Empty Bin" button, Javascript hits this URL
        if parsed_path.path == '/api/empty_bin':
            data = json.loads(post_data.decode('utf-8'))
            bin_id = data.get('id') # Get the ID of the bin they clicked
            if bin_id:
                conn = sqlite3.connect(DB_FILE)
                # Run the UPDATE query to set the fill level to 0
                conn.execute("UPDATE Smart_Bins SET Current_Fill_Level = 0 WHERE Bin_ID = ?", (bin_id,))
                conn.commit() # Save changes
                conn.close()
                
                # Tell Javascript it was a success
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success"}).encode())
                return
                
        # --- CREATE OPERATION ---
        # When the user fills out the Add Driver form and clicks Submit
        elif parsed_path.path == '/api/add_driver':
            data = json.loads(post_data.decode('utf-8'))
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            
            # First, find the highest Driver_ID so we know what ID to give the new driver
            cursor.execute("SELECT MAX(Driver_ID) FROM Drivers")
            max_id = cursor.fetchone()[0] or 0
            new_id = max_id + 1
            
            # Run the INSERT query to add the new driver to the database
            cursor.execute("INSERT INTO Drivers (Driver_ID, First_Name, Last_Name, Hire_Date) VALUES (?, ?, ?, ?)", 
                         (new_id, data.get('firstName'), data.get('lastName'), data.get('hireDate')))
            conn.commit() # Save changes
            conn.close()
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "success"}).encode())
            return
            
        # --- DELETE OPERATION ---
        # When the user clicks the red "Delete" button next to a driver
        elif parsed_path.path == '/api/delete_driver':
            data = json.loads(post_data.decode('utf-8'))
            driver_id = data.get('id') # Get the ID of the driver they want to delete
            if driver_id:
                conn = sqlite3.connect(DB_FILE)
                # Run the DELETE query to remove them from the database
                conn.execute("DELETE FROM Drivers WHERE Driver_ID = ?", (driver_id,))
                conn.commit() # Save changes
                conn.close()
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success"}).encode())
                return
                
        # If the POST request was to an unknown URL, throw an error
        self.send_error(400, "Bad Request")

# ---------------------------------------------------------
# RUNNING THE SERVER
# ---------------------------------------------------------
def run():
    # Before starting the web server, check if the database file exists.
    # If it doesn't, we call 'initialize_db()' to create the tables and sample data.
    if not os.path.exists(DB_FILE):
        ecobin_app.initialize_db()

    # Start the server on port 8000
    with socketserver.TCPServer(("", PORT), MyHandler) as httpd:
        print(f"Web Server successfully running at: http://localhost:{PORT}")
        print("Press Ctrl+C in this terminal to stop the server.")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            # Allows us to safely stop the server with Ctrl+C
            pass

# This tells Python to run the 'run()' function when we start this file
if __name__ == '__main__':
    run()
