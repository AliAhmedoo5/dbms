# ---------------------------------------------------------
# IMPORTING LIBRARIES
# ---------------------------------------------------------
from flask import Flask, request, jsonify, send_file # Flask makes web routing incredibly easy!
import sqlite3
import os
import ecobin_app

# Create our Flask application
app = Flask(__name__)
DB_FILE = 'ecobin.db'

# ---------------------------------------------------------
# 1. SERVE THE HTML FILE
# ---------------------------------------------------------
# Flask uses "decorators" (@app.route) to map URLs to Python functions.
# When the user visits the homepage ('/'), send them the index.html file!
@app.route('/')
def home():
    return send_file('index.html')


# ---------------------------------------------------------
# 2. OUR SQL API - READ OPERATIONS (GET)
# ---------------------------------------------------------
@app.route('/api/query', methods=['GET'])
def query():
    # Grab the "?type=" part of the URL (e.g. ?type=bins)
    query_type = request.args.get('type', '')
    
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Notice how much cleaner this is compared to the old code!
    if query_type == 'bins':
        sql = "SELECT * FROM Smart_Bins"
    elif query_type == 'join':
        sql = "SELECT Smart_Bins.Bin_ID, Zones.Zone_Name, Smart_Bins.Waste_Type FROM Smart_Bins JOIN Zones ON Smart_Bins.Zone_ID = Zones.Zone_ID"
    elif query_type == 'subquery':
        sql = "SELECT Bin_ID, Waste_Type, Current_Fill_Level FROM Smart_Bins WHERE Zone_ID = (SELECT Zone_ID FROM Zones WHERE Zone_Name = 'Downtown')"
    elif query_type == 'aggregate':
        sql = "SELECT Waste_Type, COUNT(Bin_ID) AS Total_Bins FROM Smart_Bins GROUP BY Waste_Type"
    elif query_type == 'drivers':
        sql = "SELECT * FROM Drivers"
    else:
        return jsonify({"error": "Bad Request"}), 400

    cursor.execute(sql)
    rows = cursor.fetchall()
    col_names = [description[0] for description in cursor.description]
    conn.close()

    # Flask's 'jsonify' automatically turns our Python dictionary into JSON for the browser!
    return jsonify({
        "columns": col_names,
        "rows": rows,
        "type": query_type
    })


# ---------------------------------------------------------
# 3. UPDATE OPERATION
# ---------------------------------------------------------
@app.route('/api/empty_bin', methods=['POST'])
def empty_bin():
    # Flask automatically parses the JSON sent from Javascript into a dictionary
    bin_id = request.json.get('id') 
    conn = sqlite3.connect(DB_FILE)
    conn.execute("UPDATE Smart_Bins SET Current_Fill_Level = 0 WHERE Bin_ID = ?", (bin_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})


# ---------------------------------------------------------
# 4. CREATE OPERATION
# ---------------------------------------------------------
@app.route('/api/add_driver', methods=['POST'])
def add_driver():
    data = request.json
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute("SELECT MAX(Driver_ID) FROM Drivers")
    new_id = (cursor.fetchone()[0] or 0) + 1
    
    cursor.execute("INSERT INTO Drivers (Driver_ID, First_Name, Last_Name, Hire_Date) VALUES (?, ?, ?, ?)", 
                 (new_id, data.get('firstName'), data.get('lastName'), data.get('hireDate')))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})


# ---------------------------------------------------------
# 5. DELETE OPERATION
# ---------------------------------------------------------
@app.route('/api/delete_driver', methods=['POST'])
def delete_driver():
    driver_id = request.json.get('id')
    conn = sqlite3.connect(DB_FILE)
    conn.execute("DELETE FROM Drivers WHERE Driver_ID = ?", (driver_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})


# ---------------------------------------------------------
# RUNNING THE SERVER
# ---------------------------------------------------------
if __name__ == '__main__':
    # Initialize DB if it doesn't exist
    if not os.path.exists(DB_FILE):
        ecobin_app.initialize_db()
        
    # Start the Flask development server on port 8000
    print("Starting Flask server...")
    app.run(port=8000, debug=True)
