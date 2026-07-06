export default function Footer() {
  return (
    <footer className="footer">
      <div className="container footer__row">
        <span>© {new Date().getFullYear()} Ocean Plastic Detection — Final Year Project</span>
        <span>Built with MobileNetV2, Flask &amp; React</span>
      </div>
    </footer>
  );
}
