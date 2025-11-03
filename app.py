from flask import Flask, render_template, request, jsonify
import sqlite3
from datetime import datetime

app = Flask(__name__)

def init_db():
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS transactions
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  description TEXT NOT NULL,
                  amount REAL NOT NULL,
                  type TEXT NOT NULL,
                  category TEXT NOT NULL,
                  date TEXT NOT NULL,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute('SELECT * FROM transactions ORDER BY date DESC')
    transactions = []
    for row in c.fetchall():
        transactions.append({
            'id': row[0],
            'description': row[1],
            'amount': row[2],
            'type': row[3],
            'category': row[4],
            'date': row[5]
        })
    conn.close()
    return jsonify(transactions)

@app.route('/api/transactions', methods=['POST'])
def add_transaction():
    data = request.json
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute('''INSERT INTO transactions (description, amount, type, category, date)
                 VALUES (?, ?, ?, ?, ?)''',
              (data['description'], data['amount'], data['type'], 
               data['category'], data['date']))
    conn.commit()
    transaction_id = c.lastrowid
    conn.close()
    return jsonify({'id': transaction_id, 'success': True})

@app.route('/api/transactions/<int:id>', methods=['DELETE'])
def delete_transaction(id):
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute('DELETE FROM transactions WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/statistics/<month>', methods=['GET'])
def get_statistics(month):
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    
    c.execute('''SELECT type, SUM(amount) FROM transactions 
                 WHERE date LIKE ? GROUP BY type''', (f'{month}%',))
    totals = {'income': 0, 'expense': 0}
    for row in c.fetchall():
        totals[row[0]] = row[1]
    
    c.execute('''SELECT category, SUM(amount) FROM transactions 
                 WHERE type = "expense" AND date LIKE ? 
                 GROUP BY category''', (f'{month}%',))
    categories = [{'name': row[0], 'value': row[1]} for row in c.fetchall()]
    
    c.execute('''SELECT date, SUM(amount) FROM transactions 
                 WHERE type = "expense" AND date LIKE ? 
                 GROUP BY date ORDER BY date''', (f'{month}%',))
    daily = [{'date': row[0], 'amount': row[1]} for row in c.fetchall()]
    
    c.execute('''SELECT substr(date, 1, 7) as month, type, SUM(amount) 
                 FROM transactions GROUP BY month, type ORDER BY month''')
    monthly = {}
    for row in c.fetchall():
        if row[0] not in monthly:
            monthly[row[0]] = {'month': row[0], 'income': 0, 'expense': 0}
        monthly[row[0]][row[1]] = row[2]
    
    conn.close()
    return jsonify({
        'totals': totals,
        'categories': categories,
        'daily': daily,
        'monthly': list(monthly.values())
    })

if __name__ == '__main__':
    app.run(debug=True)