from flask import Flask, render_template, request, redirect, url_for, session,flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename


app = Flask(__name__)
app.secret_key = 'supersecretkey'



app.config['MYSQL_HOST'] = '245124733080.mysql.pythonanywhere-services.com'
app.config['MYSQL_USER'] = '245124733080'
app.config['MYSQL_PASSWORD'] = 'Pandu@123'
app.config['MYSQL_DB'] = '245124733080$default'




mysql = MySQL(app)



# Home Page
@app.route('/')
def index():
    return render_template('index.html',page_class='index-bg')

# Destinations List (with search)
@app.route('/destinations', methods=['GET', 'POST'])
def destinations():
    search_query = request.form.get('search')
    cur = mysql.connection.cursor()
    if search_query:
        cur.execute("""
            SELECT * FROM destinations
            WHERE name LIKE %s OR location LIKE %s
        """, ('%' + search_query + '%', '%' + search_query + '%'))
    else:
        cur.execute("SELECT * FROM destinations")
    destinations = cur.fetchall()

    wishlist_items = []
    if 'username' in session:
        username = session['username']
        cur.execute("SELECT destination_id FROM wishlist WHERE username = %s", (username,))
        wishlist_items = [row[0] for row in cur.fetchall()]

    cur.close()
    return render_template('destinations.html', destinations=destinations, search_query=search_query,wishlist_items=wishlist_items,page_class='destinations-bg')

# Destination Detail
@app.route('/destination/<int:id>')
def destination_detail(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM destinations WHERE id=%s", (id,))
    destination = cur.fetchone()
    cur.close()
    if destination:
        return render_template('detail.html', destination=destination)
    else:
        return "Destination not found", 404

# Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE username=%s", (username,))
        user = cur.fetchone()
        cur.close()

        if user and check_password_hash(user[2], password):
             # Changed here!
            session['username'] = username
            session['user_id'] = user[0]
            session.modified = True
            next_page = request.form.get('next')
            if next_page and next_page.startswith('/'):
                return redirect(next_page)
            else:
                return redirect(url_for('destinations'))
        else:
            error = 'Invalid credentials'
            return render_template('login.html', error=error)
    else:
        return render_template('login.html', error=error,page_class='login-bg')


# Logout
@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('index'))

# Add Destination (login required)
@app.route('/add_destination', methods=['GET', 'POST'])
def add_destination():
    if 'username' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name']
        location = request.form['location']
        description = request.form['description']
        #image_url = request.form['image_url']
        best_time = request.form['best_time']
        entry_price = request.form['entry_price']
        image_file = request.files['image']
        image_filename = secure_filename(image_file.filename) if image_file.filename else ""

        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO destinations
            (name, location, description, image_url, best_time_to_visit, entry_price)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (name, location, description,image_filename, best_time, entry_price))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('destinations'))
    return render_template('add_destination.html',page_class='add_destination-bg')

# Only for initial setup: register an admin user
@app.cli.command('create-admin')
def create_admin():
    username = input('Enter admin username: ')
    password = input('Enter admin password: ')
    hashed_pw = generate_password_hash(password)
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO users (username, password) VALUES (%s, %s)", (username, hashed_pw))
    mysql.connection.commit()
    cur.close()
    print(f'Admin user {username} created!')





@app.route('/wishlist/toggle/<int:destination_id>', methods=['POST'])
def toggle_wishlist(destination_id):
    if 'username' not in session:
        return redirect(url_for('login'))


    username = session['username']
    cur = mysql.connection.cursor()

    # Check if already exists
    cur.execute("SELECT id FROM wishlist WHERE username = %s AND destination_id = %s", (username, destination_id))
    row = cur.fetchone()

    if row:
        cur.execute("DELETE FROM wishlist WHERE username = %s AND destination_id = %s", (username, destination_id))
    else:
        cur.execute("INSERT INTO wishlist (username, destination_id) VALUES (%s, %s)", (username, destination_id))

    mysql.connection.commit()
    cur.close()
    scroll_y = request.form.get('scrollY', '0')
    return redirect(url_for('destinations') + f"#scroll-{scroll_y}")




@app.route('/wishlist')
def wishlist():
    if 'username' not in session:
        return redirect(url_for('login', next='wishlist'))

    username = session['username']
    cur = mysql.connection.cursor()

    # Fetch wishlist destinations
    cur.execute("""
        SELECT d.*
        FROM destinations d
        JOIN wishlist w ON d.id = w.destination_id
        WHERE w.username = %s
    """, (username,))

    wishlist_destinations = cur.fetchall()
    cur.close()
    return render_template('wishlist.html', wishlist_destinations=wishlist_destinations,page_class='wishlist-bg')




@app.route('/reviews')
def reviews():
    if 'username' not in session:
        #flash('Please log in to view your reviews.', 'warning')
        return redirect(url_for('login',next='reviews'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM reviews ORDER BY id DESC")
    reviews = cur.fetchall()
    cur.close()
    return render_template('reviews.html', reviews=reviews,page_class='reviews-bg')



@app.route('/add_review', methods=['GET', 'POST'])
def add_review():
    if 'username' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        username = request.form['username']
        destination_name = request.form['destination_name']
        review_text = request.form['review_text']

        # Insert into the reviews table
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO reviews (username, destination_name, review_text)
            VALUES (%s, %s, %s)
        """, (username, destination_name, review_text))
        mysql.connection.commit()
        cur.close()

        flash('Review added successfully!', 'success')
        return redirect(url_for('reviews'))

    return render_template('add_review.html',page_class='add_review-bg')



@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Check if the username already exists
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE username = %s", (username,))
        existing_user = cur.fetchone()
        if existing_user:
            error = 'Username already exists. Please choose another one.'
        else:
            # Hash the password and insert the new user
            hashed_password = generate_password_hash(password)
            cur.execute("INSERT INTO users (username, password) VALUES (%s, %s)", (username, hashed_password))
            mysql.connection.commit()
            cur.close()
            # Redirect to login page
            return redirect(url_for('login'))
        cur.close()
    return render_template('register.html', error=error,page_class='register-bg')




@app.route('/debug_session')
def debug_session():
    return f"Session user_id: {session.get('user_id')}, username: {session.get('username')}"


if __name__ == '__main__':
    app.run(debug=True)
