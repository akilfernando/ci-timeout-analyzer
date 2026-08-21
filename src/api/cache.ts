import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

export class DiskCache {
  private cacheDir: string;

  constructor(cacheDir: string = path.join(process.cwd(), '.cache', 'godot-ci-analyzer')) {
    this.cacheDir = cacheDir;
    if (!fs.existsSync(this.cacheDir)) {
      fs.mkdirSync(this.cacheDir, { recursive: true });
    }
  }

  private hashKey(key: string): string {
    return crypto.createHash('sha256').update(key).digest('hex');
  }

  public get<T>(key: string): T | null {
    const filename = `${this.hashKey(key)}.json`;
    const filePath = path.join(this.cacheDir, filename);
    if (!fs.existsSync(filePath)) {
      return null;
    }
    try {
      const content = fs.readFileSync(filePath, 'utf-8');
      return JSON.parse(content) as T;
    } catch {
      return null;
    }
  }

  public set<T>(key: string, value: T): void {
    const filename = `${this.hashKey(key)}.json`;
    const filePath = path.join(this.cacheDir, filename);
    try {
      fs.writeFileSync(filePath, JSON.stringify(value, null, 2), 'utf-8');
    } catch (err) {
      // Ignore cache write errors
    }
  }

  public getText(key: string): string | null {
    const filename = `${this.hashKey(key)}.log`;
    const filePath = path.join(this.cacheDir, filename);
    if (!fs.existsSync(filePath)) {
      return null;
    }
    try {
      return fs.readFileSync(filePath, 'utf-8');
    } catch {
      return null;
    }
  }

  public setText(key: string, value: string): void {
    const filename = `${this.hashKey(key)}.log`;
    const filePath = path.join(this.cacheDir, filename);
    try {
      fs.writeFileSync(filePath, value, 'utf-8');
    } catch (err) {
      // Ignore cache write errors
    }
  }
}
