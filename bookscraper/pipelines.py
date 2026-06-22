# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html


# useful for handling different item types with a single interface
from itemadapter import ItemAdapter


class BookscraperPipeline:
    def process_item(self, item, spider):
        adapter = ItemAdapter(item)

        ## Strip whitespace from all string fields
        field_names = adapter.field_names()
        for field_name in field_names:
            if field_name != 'description':
                value = adapter.get(field_name)
                adapter[field_name] = value.strip()

        ## Category & Product type --> switch to lowercase
        lowecase_keys = ['category', 'product_type']
        for lowercase_key in lowecase_keys:
            value = adapter.get(lowercase_key)
            adapter[lowercase_key] = value.lower()
        
        ## Convert price to float
        price_keys = ['price','price_excl_tax', 'price_incl_tax', 'tax']
        for price_key in price_keys:
            value = adapter.get(price_key)
            value = value.replace('£', '')
            adapter[price_key] = float(value)
        
        ## Availability --> extract number of books in stock
        availability_string = adapter.get('availability')
        split_string_array = availability_string.split('(')
        if len(split_string_array) < 2:
            adapter['availability'] = 0
        else:
            availability_array = split_string_array[1].split(' ')
            adapter['availability'] = int(availability_array[0])
        
        ## Reviews --> convert string to int
        num_reviews_string = adapter.get('num_reviews')
        adapter['num_reviews'] = int(num_reviews_string)

        ## Stars --> extract number of stars as int
        stars_string = adapter.get('stars')
        split_string_array = stars_string.split(' ')
        star_text_value = split_string_array[1].lower()
        if star_text_value == 'zero':
            adapter['stars'] = 0
        elif star_text_value == 'one':
            adapter['stars'] = 1
        elif star_text_value == 'two':
            adapter['stars'] = 2
        elif star_text_value == 'three':
            adapter['stars'] = 3
        elif star_text_value == 'four':
            adapter['stars'] = 4
        elif star_text_value == 'five':
            adapter['stars'] = 5

        return item
    
import mysql.connector

class saveToMySQLPipeline:
    def __init__(self):
        self.connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password='root',
            database='books'
        )
        # create a cursor object to execute SQL queries
        self.cursor = self.connection.cursor()
    # create books table if it doesn't exist
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS books (
    id INT AUTO_INCREMENT PRIMARY KEY,
    url VARCHAR(255),
    title TEXT,
    product_type VARCHAR(255),
    price_excl_tax DECIMAL(10, 2),
    price_incl_tax DECIMAL(10, 2),
    tax DECIMAL(10, 2),
    price DECIMAL(10, 2),
    availability INT,
    num_reviews INT,
    stars INT,
    category VARCHAR(255),
    description TEXT
)''')
    def process_item(self, item, spider):
        # define insert satement and values to be inserted into the books table
        query = "INSERT INTO books (url, title, category, product_type, price, price_excl_tax, price_incl_tax, tax, availability, num_reviews, stars, description) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
        values = (
            item['url'],
            item['title'],
            item['category'],
            item['product_type'],
            item['price'],
            item['price_excl_tax'],
            item['price_incl_tax'],
            item['tax'],
            item['availability'],
            item['num_reviews'],
            item['stars'],
            item['description']
        )
        self.cursor.execute(query, values)
        # commit the transaction to save the changes to the database
        self.connection.commit()
        return item

    def close_spider(self, spider):
        # close the cursor and connection to the database when the spider is closed
        self.cursor.close()
        self.connection.close()
