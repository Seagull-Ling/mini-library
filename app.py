from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from data_manager import *
from functools import wraps
import os

app = Flask(__name__)
app.secret_key = 'library_system_secret_key_2024'

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'is_admin' not in session or not session['is_admin']:
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def login():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def do_login():
    password = request.form.get('password', '')
    accounts = get_accounts()
    
    if password == accounts['password']:
        session['logged_in'] = True
        session['is_admin'] = False
        return redirect(url_for('index'))
    elif password == accounts['administrator']:
        session['logged_in'] = True
        session['is_admin'] = True
        return redirect(url_for('index'))
    else:
        return render_template('login.html', error='密码错误！')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/index')
@login_required
def index():
    stats = get_statistics()
    return render_template('index.html', stats=stats, is_admin=session.get('is_admin', False))

@app.route('/search')
@login_required
def search():
    keyword = request.args.get('keyword', '')
    books = search_books(keyword)
    readers = search_readers(keyword)
    
    for book in books:
        book['available'] = get_book_available(book['isbn'])
    
    for reader in readers:
        unreturned = get_reader_unreturned(reader['reader_id'])
        reader['unreturned_count'] = len(unreturned)
    
    return render_template('search.html', 
                          books=books, 
                          readers=readers, 
                          keyword=keyword,
                          is_admin=session.get('is_admin', False))

@app.route('/quick_action', methods=['POST'])
@login_required
def quick_action():
    action = request.form.get('action', '')
    reader_id = request.form.get('reader_id', '')
    isbn = request.form.get('isbn', '')
    
    if action == 'borrow':
        success, message = check_out(reader_id, isbn)
    elif action == 'return':
        success, message = return_book(reader_id, isbn)
    elif action == 'lost':
        success, message = loose_book(reader_id, isbn)
    else:
        success, message = False, '未知操作'
    
    return jsonify({'success': success, 'message': message})

@app.route('/statistics')
@login_required
def statistics():
    stats = get_statistics()
    return render_template('statistics.html', stats=stats, is_admin=session.get('is_admin', False))

@app.route('/books')
@login_required
def books():
    books_list = load_books().to_dict('records')
    for book in books_list:
        book['available'] = get_book_available(book['isbn'])
    return render_template('books.html', books=books_list, is_admin=session.get('is_admin', False))

@app.route('/readers')
@login_required
def readers():
    readers_list = load_readers().to_dict('records')
    accounts = get_accounts()
    for reader in readers_list:
        unreturned = get_reader_unreturned(reader['reader_id'])
        reader['unreturned_count'] = len(unreturned)
        due = get_reader_due(reader['reader_id'], accounts['student_days'], accounts['teacher_days'])
        reader['due_count'] = len(due)
    return render_template('readers.html', readers=readers_list, is_admin=session.get('is_admin', False))

@app.route('/history')
@login_required
def history():
    history_df = load_history()
    history_list = history_df.to_dict('records')
    for record in history_list:
        if pd.notna(record['date_time']):
            record['date_time'] = record['date_time'].strftime('%Y-%m-%d %H:%M:%S')
    return render_template('history.html', history=history_list, is_admin=session.get('is_admin', False))

@app.route('/admin')
@admin_required
def admin():
    accounts = get_accounts()
    return render_template('admin.html', accounts=accounts)

@app.route('/admin/add_book', methods=['POST'])
@admin_required
def add_book_route():
    book_data = {
        'isbn': request.form.get('isbn', ''),
        'title': request.form.get('title', ''),
        'author': request.form.get('author', ''),
        'publisher': request.form.get('publisher', ''),
        'publish_date': request.form.get('publish_date', ''),
        'page_number': request.form.get('page_number', 0),
        'price': request.form.get('price', ''),
        'subject': request.form.get('subject', ''),
        'total_number': int(request.form.get('total_number', 1)),
        'call_no': request.form.get('call_no', ''),
        'summary': request.form.get('summary', ''),
        'location': request.form.get('location', '')
    }
    
    existing = get_book_by_isbn(book_data['isbn'])
    if existing:
        books_df = load_books()
        idx = books_df[books_df['isbn'] == book_data['isbn']].index
        if len(idx) > 0:
            books_df.loc[idx[0], 'total_number'] += book_data['total_number']
            save_books(books_df)
            message = '书籍已存在，馆藏数量已更新'
        else:
            message = '操作失败'
    else:
        add_book(book_data)
        message = '书籍添加成功'
    
    return jsonify({'success': True, 'message': message})

@app.route('/admin/add_reader', methods=['POST'])
@admin_required
def add_reader_route():
    reader_data = {
        'reader_id': request.form.get('reader_id', ''),
        'name': request.form.get('name', ''),
        'gender': request.form.get('gender', ''),
        'unit': request.form.get('unit', ''),
        'access': '开通',
        'quota': int(request.form.get('quota', 2))
    }
    
    existing = get_reader_by_id(reader_data['reader_id'])
    if existing:
        return jsonify({'success': False, 'message': '读者ID已存在'})
    
    add_reader(reader_data)
    return jsonify({'success': True, 'message': '读者添加成功'})

@app.route('/admin/update_access', methods=['POST'])
@admin_required
def update_access():
    reader_id = request.form.get('reader_id', '')
    access = request.form.get('access', '')
    
    if update_reader_access(reader_id, access):
        return jsonify({'success': True, 'message': '权限更新成功'})
    return jsonify({'success': False, 'message': '读者不存在'})

@app.route('/admin/update_settings', methods=['POST'])
@admin_required
def update_settings():
    accounts = get_accounts().to_dict()
    
    if request.form.get('institution'):
        accounts['institution'] = request.form.get('institution')
    if request.form.get('password'):
        accounts['password'] = request.form.get('password')
    if request.form.get('administrator'):
        accounts['administrator'] = request.form.get('administrator')
    if request.form.get('student_days'):
        accounts['student_days'] = int(request.form.get('student_days'))
    if request.form.get('teacher_days'):
        accounts['teacher_days'] = int(request.form.get('teacher_days'))
    
    save_accounts(accounts)
    return jsonify({'success': True, 'message': '设置更新成功'})

@app.route('/admin/reset_history', methods=['POST'])
@admin_required
def reset_history():
    history_df = load_history()
    history_df = history_df.iloc[0:0]
    save_history(history_df)
    return jsonify({'success': True, 'message': '借阅记录已重置'})

@app.route('/api/reader/<reader_id>')
@login_required
def api_reader(reader_id):
    reader = get_reader_by_id(reader_id)
    if not reader:
        return jsonify({'success': False, 'message': '读者不存在'})
    
    accounts = get_accounts()
    unreturned = get_reader_unreturned(reader_id)
    unreturned_list = []
    for _, row in unreturned.iterrows():
        unreturned_list.append({
            'isbn': row['isbn'],
            'title': row['title'],
            'date_time': row['date_time'].strftime('%Y-%m-%d %H:%M:%S') if pd.notna(row['date_time']) else ''
        })
    
    due = get_reader_due(reader_id, accounts['student_days'], accounts['teacher_days'])
    due_list = []
    for _, row in due.iterrows():
        due_list.append({
            'isbn': row['isbn'],
            'title': row['title'],
            'return_date': row['return_date'].strftime('%Y-%m-%d %H:%M:%S') if pd.notna(row.get('return_date')) else ''
        })
    
    return jsonify({
        'success': True,
        'reader': reader,
        'unreturned': unreturned_list,
        'due': due_list
    })

@app.route('/api/book/<isbn>')
@login_required
def api_book(isbn):
    book = get_book_by_isbn(isbn)
    if not book:
        return jsonify({'success': False, 'message': '书籍不存在'})
    
    book['available'] = get_book_available(isbn)
    
    history_df = load_history()
    book_history = history_df[history_df['isbn'] == isbn].head(10)
    history_list = []
    for _, row in book_history.iterrows():
        history_list.append({
            'date_time': row['date_time'].strftime('%Y-%m-%d %H:%M:%S') if pd.notna(row['date_time']) else '',
            'reader_name': row['reader_name'],
            'action': row['action']
        })
    
    return jsonify({
        'success': True,
        'book': book,
        'history': history_list
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
