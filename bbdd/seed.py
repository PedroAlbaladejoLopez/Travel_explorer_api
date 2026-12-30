# Datos ficticios: duración y precio orientativos, no información turística verificada.
DATA = [
('Roma','Italia','Europa',41.9028,12.4964,'Coliseo|Museos Vaticanos|Foro Romano|Fontana di Trevi|Trastevere'),
('Florencia','Italia','Europa',43.7696,11.2558,'Galería Uffizi|Duomo|Ponte Vecchio|Palazzo Pitti|Jardines de Boboli'),
('París','Francia','Europa',48.8566,2.3522,'Torre Eiffel|Louvre|Montmartre|Crucero por el Sena|Museo de Orsay'),
('Lisboa','Portugal','Europa',38.7223,-9.1393,'Torre de Belém|Alfama|Monasterio de los Jerónimos|Tranvía histórico|Oceanario'),
('Londres','Reino Unido','Europa',51.5074,-0.1278,'British Museum|Torre de Londres|Westminster|Hyde Park|Mercado de Camden'),
('Madrid','España','Europa',40.4168,-3.7038,'Museo del Prado|Palacio Real|Retiro|Plaza Mayor|Reina Sofía'),
('Barcelona','España','Europa',41.3874,2.1686,'Sagrada Familia|Park Güell|Barrio Gótico|Casa Batlló|Montjuïc'),
('Praga','Chequia','Europa',50.0755,14.4378,'Castillo|Puente de Carlos|Reloj astronómico|Barrio judío|Petřín'),
('Reikiavik','Islandia','Europa',64.1466,-21.9426,'Círculo Dorado|Hallgrímskirkja|Laguna geotermal|Avistamiento de ballenas|Museo marítimo'),
('Kioto','Japón','Asia',35.0116,135.7681,'Fushimi Inari|Kinkaku-ji|Arashiyama|Gion|Kiyomizu-dera'),
('Tokio','Japón','Asia',35.6762,139.6503,'Asakusa|Shibuya|Parque Ueno|Meiji Jingu|Akihabara'),
('Singapur','Singapur','Asia',1.3521,103.8198,'Gardens by the Bay|Marina Bay|Chinatown|Sentosa|Jardín botánico'),
('Bangkok','Tailandia','Asia',13.7563,100.5018,'Gran Palacio|Wat Pho|Wat Arun|Mercado flotante|Ruta gastronómica'),
('Nueva York','Estados Unidos','América del Norte',40.7128,-74.0060,'Central Park|Estatua de la Libertad|Metropolitan Museum|Brooklyn Bridge|Times Square'),
('Vancouver','Canadá','América del Norte',49.2827,-123.1207,'Stanley Park|Granville Island|Capilano|Grouse Mountain|Gastown'),
('Buenos Aires','Argentina','América del Sur',-34.6037,-58.3816,'Recoleta|San Telmo|Caminito|Teatro Colón|Espectáculo de tango'),
('Cusco','Perú','América del Sur',-13.532,-71.9675,'Sacsayhuamán|Qorikancha|Valle Sagrado|San Blas|Mercado San Pedro'),
('Ciudad del Cabo','Sudáfrica','África',-33.9249,18.4241,'Table Mountain|Robben Island|Kirstenbosch|Cabo de Buena Esperanza|Bo-Kaap'),
('Marrakech','Marruecos','África',31.6295,-7.9811,'Medina|Jardín Majorelle|Palacio Bahía|Zocos|Plaza Jemaa el-Fna'),
('Sídney','Australia','Oceanía',-33.8688,151.2093,'Ópera de Sídney|Bondi Beach|Harbour Bridge|Taronga Zoo|Jardín botánico')]
def seed(c,hash_password):
    """Carga roles, usuarios, catálogo, favoritos y un viaje de ejemplo."""
    c.executemany('INSERT INTO roles VALUES (?,?)',[(1,'ADMIN'),(2,'USER')])
    for i,name in enumerate(['admin','user','ana','lucas','marta','david','elena','pablo','sofia','alba','jorge'],1):
        c.execute('INSERT INTO users VALUES (?,?,?,?,?)',(i,name,name+'@example.test',hash_password('Admin123!' if i==1 else 'User123!'),1 if i==1 else 2))
    for i,(name,country,continent,lat,lon,acts) in enumerate(DATA,1):
        c.execute('INSERT INTO destinations (id,name,city,country,continent,description,image,latitude,longitude) VALUES (?,?,?,?,?,?,?,?,?)',(i,name,name,country,continent,f'Descubre el patrimonio, la cultura y las experiencias de {name}.',f'/images/destination-{i}.svg',lat,lon))
        for j,a in enumerate(acts.split('|')):
            c.execute('INSERT INTO activities(destination_id,name,description,duration_minutes,price,image) VALUES (?,?,?,?,?,?)',(i,a,f'Experiencia turística: {a} en {name}.',[180,120,240,90,150][j],[25,15,40,0,20][j],f'/images/activity-{(i-1)*5+j+1}.jpg'))
        for u in range(2,2+max(0,10-(i-1)//2)):
            c.execute('INSERT INTO favorites(user_id,destination_id) VALUES (?,?)',(u,i))
    c.execute("INSERT INTO trips VALUES (1,2,'Italia cultural','Viaje de ejemplo','2027-05-01',8)")
    c.executemany('INSERT INTO trip_destinations VALUES (?,?,?,?,?)',[(1,1,1,1,60),(2,1,2,2,0)])
    c.executemany('INSERT INTO trip_activities(id,trip_destination_id,activity_id) VALUES (?,?,?)',[(1,1,1),(2,1,2),(3,2,6)])
