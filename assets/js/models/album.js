'use strict';

// Catalog indices stay stable while the filtered order changes.
class AlbumModel {
  names = [];
  favorites = new Set();
  visible = [];
  selected = -1;
  #keys = [];
  #entries = [];

  static normalize(text) {
    return text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/g, 'd');
  }

  load(entries, saved) {
    const valid = s => typeof s === 'string' && s.length && !/[/\\]/.test(s) && s !== '..' && s !== '.';
    if (!Array.isArray(entries) || !entries.every(p => valid(p?.file) && valid(p?.thumb))) return false;
    this.#entries = entries;
    this.names = entries.map(p => p.file);
    this.#keys = this.names.map(AlbumModel.normalize);
    this.favorites = new Set(Array.isArray(saved) ? saved : []);
    this.filter('', false);
    return true;
  }

  filter(query, starred) {
    const text = AlbumModel.normalize(query.trim());
    this.visible = [];
    this.names.forEach((name, index) => {
      if ((!starred || this.favorites.has(name)) && this.#keys[index].includes(text)) {
        this.visible.push(index);
      }
    });
    if (!this.visible.includes(this.selected)) this.selected = this.visible[0] ?? -1;
  }

  adjacent(index, step) {
    const n = this.visible.length;
    if (!n) return -1;
    return this.visible[(this.visible.indexOf(index) + step + n) % n];
  }

  toggleFavorite() {
    if (this.selected < 0) return;
    const name = this.names[this.selected];
    if (!this.favorites.delete(name)) this.favorites.add(name);
  }

  isClip(index) {
    return /\.(mp4|webm)$/i.test(this.names[index]);
  }

  dimensions(index) {
    const { width, height } = this.#entries[index];
    if (Number.isSafeInteger(width) && width > 0 && Number.isSafeInteger(height) && height > 0)
      return { width, height };
  }

  compact(index) {
    const name = this.#entries[index].compact;
    return typeof name === 'string' && /^compact-[a-f0-9]{24}-[a-f0-9]{16}\.webp$/.test(name)
      ? '3d/thumbs/' + name : this.display(index);
  }

  display(index) {
    const name = this.#entries[index].preview;
    return typeof name === 'string' && /^view-[a-f0-9]{24}-[a-f0-9]{16}\.webp$/.test(name)
      ? '3d/thumbs/' + name : this.original(index);
  }

  original(index) {
    return '3d/' + encodeURIComponent(this.names[index]);
  }
}

if (typeof module !== 'undefined') module.exports = AlbumModel;
