-- Демонстрационные данные. Пользователи создаются в db.py (пароли хешируются).

INSERT INTO categories (id, name, sort_order) VALUES
    (1, 'Пиццы', 1),
    (2, 'Напитки', 2),
    (3, 'Закуски', 3),
    (4, 'Десерты', 4);

INSERT INTO products (id, category_id, name, description, size_label, price) VALUES
    (1,  1, 'Маргарита',        'Томатный соус, моцарелла, базилик',              '30 см', 450),
    (2,  1, 'Маргарита',        'Томатный соус, моцарелла, базилик',              '40 см', 650),
    (3,  1, 'Пепперони',        'Томатный соус, моцарелла, пепперони',            '30 см', 550),
    (4,  1, 'Пепперони',        'Томатный соус, моцарелла, пепперони',            '40 см', 750),
    (5,  1, 'Четыре сыра',      'Моцарелла, дор-блю, пармезан, чеддер',           '30 см', 590),
    (6,  1, 'Четыре сыра',      'Моцарелла, дор-блю, пармезан, чеддер',           '40 см', 790),
    (7,  1, 'Гавайская',        'Соус, моцарелла, ветчина, ананас',               '30 см', 570),
    (8,  1, 'Гавайская',        'Соус, моцарелла, ветчина, ананас',               '40 см', 770),
    (9,  1, 'Мясная',           'Соус, моцарелла, пепперони, бекон, ветчина',     '30 см', 690),
    (10, 1, 'Мясная',           'Соус, моцарелла, пепперони, бекон, ветчина',     '40 см', 850),
    (11, 2, 'Кока-Кола',        'Классическая, охлаждённая',                      '0,5 л', 150),
    (12, 2, 'Апельсиновый сок', 'Свежевыжатый',                                   '0,3 л', 130),
    (13, 2, 'Чай',              'Чёрный или зелёный с лимоном',                   '300 мл', 90),
    (14, 2, 'Морс',             'Клюквенный домашний',                            '0,4 л', 120),
    (15, 3, 'Картофель фри',    'Хрустящий, с морской солью',                     '150 г', 180),
    (16, 3, 'Сырные палочки',   'Моцарелла в панировке, соус ранч',               '6 шт.', 260),
    (17, 3, 'Крылья BBQ',       'Куриные крылья в соусе барбекю',                 '8 шт.', 390),
    (18, 4, 'Чизкейк',          'Классический нью-йоркский',                      '120 г', 250),
    (19, 4, 'Шоколадный брауни', 'С грецким орехом',                              '100 г', 220),
    (20, 4, 'Тирамису',         'Савоярди, маскарпоне, эспрессо',                 '110 г', 280);

INSERT INTO clients (id, name, phone, address, note) VALUES
    (1, 'Иванов Иван',      '+7 900 111-22-33', 'ул. Ленина, д. 12, кв. 45',      'Постоянный клиент'),
    (2, 'Петрова Анна',     '+7 900 222-33-44', 'пр. Мира, д. 8, кв. 101',        ''),
    (3, 'Сидоров Пётр',     '+7 900 333-44-55', 'ул. Гагарина, д. 3, кв. 7',      'Без лука'),
    (4, 'Кузнецова Мария',  '+7 900 444-55-66', 'ул. Садовая, д. 20, кв. 15',     '');

-- Заказы: 1..4 сегодня, 5..6 вчера, 7..8 два дня назад.
INSERT INTO orders (id, user_id, client_id, order_type, status, address, comment, total, created_at, updated_at) VALUES
    (1, 2, 1, 'delivery', 'completed', 'ул. Ленина, д. 12, кв. 45', '', 900,
        datetime('now', 'localtime', '-3 hours'), datetime('now', 'localtime', '-2 hours')),
    (2, 2, NULL, 'pickup', 'ready', '', 'Приборы не нужны', 1080,
        datetime('now', 'localtime', '-1 hours'), datetime('now', 'localtime', '-20 minutes')),
    (3, 2, 2, 'delivery', 'preparing', 'пр. Мира, д. 8, кв. 101', 'Позвонить за 10 минут', 1180,
        datetime('now', 'localtime', '-40 minutes'), datetime('now', 'localtime', '-30 minutes')),
    (4, 2, 3, 'pickup', 'accepted', '', '', 660,
        datetime('now', 'localtime', '-10 minutes'), datetime('now', 'localtime', '-10 minutes')),
    (5, 1, 2, 'delivery', 'completed', 'пр. Мира, д. 8, кв. 101', '', 1260,
        datetime('now', 'localtime', '-1 day', '-5 hours'), datetime('now', 'localtime', '-1 day', '-4 hours')),
    (6, 2, 1, 'pickup', 'completed', '', '', 1320,
        datetime('now', 'localtime', '-1 day', '-2 hours'), datetime('now', 'localtime', '-1 day', '-1 hours')),
    (7, 2, 3, 'pickup', 'cancelled', '', 'Клиент не пришёл', 650,
        datetime('now', 'localtime', '-2 days', '-3 hours'), datetime('now', 'localtime', '-2 days', '-2 hours')),
    (8, 2, 4, 'delivery', 'completed', 'ул. Садовая, д. 20, кв. 15', '', 970,
        datetime('now', 'localtime', '-2 days', '-6 hours'), datetime('now', 'localtime', '-2 days', '-5 hours'));

INSERT INTO order_items (order_id, product_id, qty, price, sum) VALUES
    (1, 4, 1, 750, 750), (1, 11, 1, 150, 150),
    (2, 1, 2, 450, 900), (2, 15, 1, 180, 180),
    (3, 6, 1, 790, 790), (3, 17, 1, 390, 390),
    (4, 7, 1, 570, 570), (4, 13, 1, 90, 90),
    (5, 10, 1, 850, 850), (5, 11, 1, 150, 150), (5, 16, 1, 260, 260),
    (6, 3, 2, 550, 1100), (6, 19, 1, 220, 220),
    (7, 2, 1, 650, 650),
    (8, 5, 1, 590, 590), (8, 12, 1, 130, 130), (8, 18, 1, 250, 250);

INSERT INTO deliveries (order_id, courier_name, address, status, created_at, delivered_at) VALUES
    (1, 'Волков Дмитрий', 'ул. Ленина, д. 12, кв. 45', 'delivered',
        datetime('now', 'localtime', '-2 hours'), datetime('now', 'localtime', '-2 hours')),
    (5, 'Соколов Артём', 'пр. Мира, д. 8, кв. 101', 'delivered',
        datetime('now', 'localtime', '-1 day', '-4 hours'), datetime('now', 'localtime', '-1 day', '-4 hours')),
    (8, 'Соколов Артём', 'ул. Садовая, д. 20, кв. 15', 'delivered',
        datetime('now', 'localtime', '-2 days', '-5 hours'), datetime('now', 'localtime', '-2 days', '-5 hours'));

INSERT INTO order_status_history (order_id, status, changed_by, changed_at) VALUES
    (1, 'accepted', 2, datetime('now', 'localtime', '-3 hours')),
    (1, 'preparing', 2, datetime('now', 'localtime', '-3 hours')),
    (1, 'ready', 3, datetime('now', 'localtime', '-2 hours')),
    (1, 'delivering', 2, datetime('now', 'localtime', '-2 hours')),
    (1, 'completed', 2, datetime('now', 'localtime', '-2 hours')),
    (2, 'accepted', 2, datetime('now', 'localtime', '-1 hours')),
    (2, 'preparing', 3, datetime('now', 'localtime', '-40 minutes')),
    (2, 'ready', 3, datetime('now', 'localtime', '-20 minutes')),
    (3, 'accepted', 2, datetime('now', 'localtime', '-40 minutes')),
    (3, 'preparing', 3, datetime('now', 'localtime', '-30 minutes')),
    (4, 'accepted', 2, datetime('now', 'localtime', '-10 minutes')),
    (5, 'accepted', 1, datetime('now', 'localtime', '-1 day', '-5 hours')),
    (5, 'completed', 1, datetime('now', 'localtime', '-1 day', '-4 hours')),
    (6, 'accepted', 2, datetime('now', 'localtime', '-1 day', '-2 hours')),
    (6, 'completed', 2, datetime('now', 'localtime', '-1 day', '-1 hours')),
    (7, 'accepted', 2, datetime('now', 'localtime', '-2 days', '-3 hours')),
    (7, 'cancelled', 2, datetime('now', 'localtime', '-2 days', '-2 hours')),
    (8, 'accepted', 2, datetime('now', 'localtime', '-2 days', '-6 hours')),
    (8, 'completed', 2, datetime('now', 'localtime', '-2 days', '-5 hours'));
