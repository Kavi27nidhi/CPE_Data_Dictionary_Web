export default function FilterInput({ value, onChange, placeholder, type = "text" }) {
  return (
    <input
      type={type}
      value={value}
      onChange={e => onChange(e.target.value)}
      placeholder={placeholder}
      className="filter-input"
      onClick={e => e.stopPropagation()} /* prevent header sort clicks */
    />
  );
}
