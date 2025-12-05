import psycopg2

conn = psycopg2.connect(database="netology_db", user="postgres", password="****")

def create_db(conn):
    """Создаем структуру БД: таблицы clients и phones"""
    with conn.cursor() as cur:
        cur.execute('''
        CREATE TABLE IF NOT EXISTS clients(
            client_id SERIAL PRIMARY KEY,
            first_name VARCHAR (100) NOT NULL,
            last_name VARCHAR (100) NOT NULL,
            email VARCHAR (255) UNIQUE NOT NULL);
        ''')

        cur.execute('''
        CREATE TABLE IF NOT EXISTS phones(
            phone_id SERIAL PRIMARY KEY,
            client_id INTEGER NOT NULL REFERENCES clients(client_id) ON DELETE CASCADE,
            phone VARCHAR(10) NOT NULL,
            UNIQUE(client_id, phone)); 
        ''')
    conn.commit()


def add_client(conn, first_name, last_name, email, phones=None):
    """Добавляет нового клиента и его телефоны. Возвращает client_id."""
    with conn.cursor() as cur:
        cur.execute("INSERT INTO clients(first_name, last_name, email) VALUES (%s, %s, %s) RETURNING client_id;",
                     (first_name, last_name, email)
                     )
        client_id = cur.fetchone()[0]

        if phones:
            for phone in phones:
                cur.execute("INSERT INTO phones (client_id, phone) VALUES (%s, %s);",
                            (client_id, phone)
                            )
    conn.commit()
    return client_id


def add_phone(conn, client_id, phone):
    """Добавляет телефон для существующего клиента"""
    with conn.cursor() as cur:
        cur.execute("INSERT INTO phones(client_id, phone) VALUES (%s, %s);",
                     (client_id, phone)
                    )
        conn.commit()

def change_client(conn, client_id, first_name=None, last_name=None, email=None, phones=None):
    """Изменяет данные о клиенте"""
    with conn.cursor() as cur:
        # Обновляем данные клиента
        if first_name:
            cur.execute("UPDATE clients SET first_name = %s WHERE client_id = %s;",
                        (first_name, client_id)
                        )
        if last_name:
            cur.execute("UPDATE clients SET last_name = %s WHERE client_id = %s;",
                        (last_name, client_id)
                        )
        if email:
            cur.execute("UPDATE clients SET email = %s WHERE client_id = %s;",
                        (email, client_id)
                        )
        # Если переданы телефоны — заменяем все существующие на новые
        if phones is not None:
            # Удаляем старые телефоны
            cur.execute("DELETE FROM phones WHERE client_id = %s;", (client_id,))
            # Добавляем новые
            for phone in phones:
                cur.execute("INSERT INTO phones(client_id, phone) VALUES (%s, %s)",
                            (client_id, phone)
                            )
        conn.commit()

def delete_client(conn, client_id):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM clients WHERE client_id = %s;",
                    (client_id)
                    )
        conn.commit()

def find_client(conn, first_name=None, last_name=None, email=None, phone=None):
    """Находит клиента по указанным данным"""
    with conn.cursor() as cur:
        query = """
        SELECT c.client_id, c.first_name, с.last_name, c.email
            array_agg(p.phone) AS c.phones
        FROM clients c
        LEFT JOIN phones p ON  c.client_id = p.client_id
        WHERE 1 = 1
        """

        params = []

        if first_name:
            query += " AND c.first_name ILIKE %s"
            params.append(f'%{first_name}%')

        if last_name:
            query += " AND c.last_name ILIKE %s"
            params.append(f'%{last_name}%')

        if email:
            query += " AND c.email ILIKE %s"
            params.append(f'%{email}%')

        if phone:
            query += " AND c.phone ILIKE %s"
            params.append(f'%{phone}%')

        query += " GROUP BY c.client_id c.first_name, c.last_name, c.email"

        cur.execute(query, params)
        return cur.fetchall()


    # Пример использования
if __name__ == "__main__":
    try:
        # Создаем таблицы
        create_db(conn)

        # Добавляем клиента
        client_id = add_client(
            conn,
            "Иван",
            "Иванов",
            "ivano@example.com",
            phones=["1285567890", "0987954321"]
        )
        print(f"Добавлен клиент с ID: {client_id}")

        # Добавляем дополнительный телефон
        add_phone(conn, client_id, "5555555555")

        # Ищем клиента
        results = find_client(conn, first_name="Иван")
        for row in results:
            print(row)

        # Обновляем данные
        change_client(
            conn,
            client_id,
            first_name="Иван",
            last_name="Петров",
            phones=["1111111111"]
        )

        # Удаляем клиента
        delete_client(conn, client_id)

    except Exception as e:
        print(f"Ошибка: {e}")
    finally:
        conn.close()
