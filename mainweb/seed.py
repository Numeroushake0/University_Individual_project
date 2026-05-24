from app import app, db
from models import Hardware

test_data = [
    Hardware(name='Intel Core i3-12100F', category='CPU', price=100.0, performance_score=35),
    Hardware(name='AMD Ryzen 5 5600', category='CPU', price=140.0, performance_score=60),
    Hardware(name='Intel Core i5-13400F', category='CPU', price=210.0, performance_score=75),
    Hardware(name='AMD Ryzen 7 7800X3D', category='CPU', price=400.0, performance_score=95),
    Hardware(name='Intel Core i9-14900K', category='CPU', price=600.0, performance_score=100),

    Hardware(name='NVIDIA GTX 1650', category='GPU', price=150.0, performance_score=30),
    Hardware(name='AMD Radeon RX 6600', category='GPU', price=220.0, performance_score=55),
    Hardware(name='NVIDIA RTX 4060 Ti', category='GPU', price=400.0, performance_score=75),
    Hardware(name='AMD Radeon RX 7900 XTX', category='GPU', price=950.0, performance_score=95),
    Hardware(name='NVIDIA RTX 4090', category='GPU', price=1600.0, performance_score=100)
]

def seed_database():
    with app.app_context():
        
        Hardware.query.delete()
        
        for item in test_data:
            db.session.add(item)
            
        db.session.commit()
        print("✅ Базу даних успішно заповнено тестовими комплектуючими!")
        print(f"Додано деталей: {len(test_data)}")

if __name__ == '__main__':
    seed_database()