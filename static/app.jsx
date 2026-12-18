const { useEffect, useState } = React;

function Gallery({ items }) {
    const [current, setCurrent] = useState(0);

    // Самодельный контрол: переключатель изображений галереи.
    function changeSlide(step) {
        if (items.length === 0) return;
        setCurrent((current + step + items.length) % items.length);
    }

    if (items.length === 0) return <p>Изображений пока нет.</p>;

    return (
        <div className="gallery-slider">
            <img
                src={items[current].image}
                alt={items[current].title}
                onError={(event) => { event.target.src = "/static/images/workspace.svg"; }}
            />
            <div className="slider-controls">
                <button onClick={() => changeSlide(-1)}>Назад</button>
                <span>{current + 1} / {items.length}</span>
                <button onClick={() => changeSlide(1)}>Вперёд</button>
            </div>
            <h3>{items[current].title}</h3>
        </div>
    );
}

function App() {
    const [gallery, setGallery] = useState([]);
    const [news, setNews] = useState([]);
    const [weather, setWeather] = useState(null);
    const [form, setForm] = useState({ name: "", email: "", message: "" });
    const [status, setStatus] = useState("");

    useEffect(() => {
        fetch("/api/content")
            .then(response => response.json())
            .then(data => {
                setGallery(data.gallery);
                setNews(data.news);
            })
            .catch(() => setStatus("Не удалось загрузить содержимое сайта"));

        fetch("/api/weather")
            .then(response => response.json())
            .then(data => setWeather(data))
            .catch(() => setWeather({ error: "Погода сейчас недоступна" }));
    }, []);

    function updateField(event) {
        setForm({ ...form, [event.target.name]: event.target.value });
    }

    async function sendFeedback(event) {
        event.preventDefault();
        setStatus("");
        try {
            const response = await fetch("/api/feedback", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(form)
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.error);
            setStatus(result.message);
            setForm({ name: "", email: "", message: "" });
        } catch (error) {
            setStatus(error.message || "Ошибка отправки");
        }
    }

    return (
        <>
            <header className="header">
                <a className="logo" href="#home">СИНДИКАТ</a>
                <nav>
                    <a href="#about">О компании</a><a href="#gallery">Галерея</a>
                    <a href="#news">Новости</a><a href="#contacts">Контакты</a>
                </nav>
            </header>

            <main>
                <section className="hero" id="home">
                    <div><p className="eyebrow">НАДЁЖНОСТЬ • КАЧЕСТВО • РЕЗУЛЬТАТ</p>
                    <h1>Создаём решения,<br/>которые работают</h1>
                    <p>Мы помогаем воплощать идеи в реальные проекты.</p>
                    <a className="main-button" href="#about">Узнать о нас</a></div>
                </section>

                <section className="section about" id="about">
                    <p className="eyebrow">КТО МЫ</p><h2>О компании</h2>
                    <p>Наша компания — команда специалистов, которая ценит качество, ответственность и открытость. Мы работаем над проектами, внимательно относимся к задачам клиентов и постоянно развиваемся.</p>
                    <div className="weather">
                        <b>Погода в Москве:</b> {weather ? (weather.error || `${weather.temperature} °C`) : "Загрузка..."}
                        <small>Данные предоставлены сервисом Open-Meteo</small>
                    </div>
                </section>

                <section className="section light" id="gallery">
                    <p className="eyebrow">НАШИ РАБОТЫ</p><h2>Галерея</h2>
                    <Gallery items={gallery} />
                </section>

                <section className="section" id="news">
                    <p className="eyebrow">СОБЫТИЯ</p><h2>Новости</h2>
                    <div className="news-grid">
                        {news.map(item => <article className="news-card" key={item.id}>
                            <small>{item.created_at}</small><h3>{item.title}</h3><p>{item.text}</p>
                        </article>)}
                    </div>
                </section>

                <section className="section contact-section" id="contacts">
                    <p className="eyebrow">БУДЕМ НА СВЯЗИ</p><h2>Форма обратной связи</h2>
                    <form className="contact-form" onSubmit={sendFeedback}>
                        <label>Ваше имя<input name="name" value={form.name} onChange={updateField} required /></label>
                        <label>Email<input type="email" name="email" value={form.email} onChange={updateField} required /></label>
                        <label>Сообщение<textarea name="message" value={form.message} onChange={updateField} required /></label>
                        <button className="main-button">Отправить</button>
                        {status && <p className="form-status">{status}</p>}
                    </form>
                </section>
            </main>

            <footer className="footer">
                <div><b>СИНДИКАТ</b><p>Официальный сайт компании</p></div>
                <nav><a href="#about">О компании</a><a href="#gallery">Галерея</a><a href="#news">Новости</a><a href="#contacts">Контакты</a></nav>
                <a href="/admin/login">Вход для администратора</a>
            </footer>
        </>
    );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);

