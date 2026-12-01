/**
 * Модуль сквозного шифрования сообщений (AES-GCM через Web Crypto API).
 * Сообщения шифруются на клиенте перед отправкой и расшифровываются только на клиенте.
 * Сервер хранит только зашифрованные данные.
 */

// Глобальное хранилище ключей чатов: chatId -> CryptoKey
const chatKeys = new Map();

function normalizeBase64(value) {
  if (typeof value !== 'string') {
    throw new Error('Expected base64 string');
  }

  const normalized = value
    .trim()
    .replace(/-/g, '+')
    .replace(/_/g, '/')
    .replace(/\s+/g, '');

  const padding = normalized.length % 4;
  return padding === 0 ? normalized : normalized + '='.repeat(4 - padding);
}

function decodeBase64ToBytes(value) {
  const normalized = normalizeBase64(value);
  return Uint8Array.from(atob(normalized), c => c.charCodeAt(0));
}

/**
 * Генерирует случайный ключ для чата (AES-GCM, 256 бит)
 * @returns {Promise<CryptoKey>}
 */
export async function generateChatKey() {
  return await window.crypto.subtle.generateKey(
    {
      name: 'AES-GCM',
      length: 256
    },
    true, // extractable для экспорта/импорта
    ['encrypt', 'decrypt']
  );
}

/**
 * Экспортирует ключ в формат для передачи (base64)
 * @param {CryptoKey} key
 * @returns {Promise<string>}
 */
export async function exportKey(key) {
  const raw = await window.crypto.subtle.exportKey('raw', key);
  return btoa(String.fromCharCode(...new Uint8Array(raw)));
}

/**
 * Импортирует ключ из base64 строки
 * @param {string} keyBase64
 * @returns {Promise<CryptoKey>}
 */
export async function importKey(keyBase64) {
  const raw = decodeBase64ToBytes(keyBase64);
  return await window.crypto.subtle.importKey(
    'raw',
    raw,
    {
      name: 'AES-GCM',
      length: 256
    },
    true, // extractable для экспорта/импорта
    ['encrypt', 'decrypt']
  );
}

/**
 * Шифрует текст сообщения
 * @param {string} plaintext - Исходный текст
 * @param {CryptoKey} key - Ключ шифрования
 * @returns {Promise<string>} - Зашифрованный текст в формате base64 (iv + ciphertext)
 */
export async function encryptMessage(plaintext, key) {
  const encoder = new TextEncoder();
  const data = encoder.encode(plaintext);
  
  // Генерируем случайный IV (12 байт для AES-GCM)
  const iv = window.crypto.getRandomValues(new Uint8Array(12));
  
  const encrypted = await window.crypto.subtle.encrypt(
    {
      name: 'AES-GCM',
      iv: iv
    },
    key,
    data
  );
  
  // Объединяем IV и зашифрованные данные
  const encryptedArray = new Uint8Array(encrypted);
  const combined = new Uint8Array(iv.length + encryptedArray.length);
  combined.set(iv);
  combined.set(encryptedArray, iv.length);
  
  // Возвращаем в base64
  return btoa(String.fromCharCode(...combined));
}

/**
 * Расшифровывает текст сообщения
 * @param {string} encryptedBase64 - Зашифрованный текст (iv + ciphertext)
 * @param {CryptoKey} key - Ключ расшифровки
 * @returns {Promise<string>} - Исходный текст
 */
export async function decryptMessage(encryptedBase64, key) {
  if (typeof encryptedBase64 !== 'string' || !encryptedBase64.trim()) {
    return encryptedBase64 || '';
  }

  try {
    const combined = decodeBase64ToBytes(encryptedBase64);

    // Извлекаем IV (первые 12 байт)
    const iv = combined.slice(0, 12);
    const ciphertext = combined.slice(12);

    if (iv.length !== 12 || ciphertext.length === 0) {
      return '[Ошибка расшифровки]';
    }

    const decrypted = await window.crypto.subtle.decrypt(
      {
        name: 'AES-GCM',
        iv: iv
      },
      key,
      ciphertext
    );

    const decoder = new TextDecoder();
    return decoder.decode(decrypted);
  } catch (error) {
    // Возвращаем сообщение об ошибке вместо ciphertext
    return '[Ошибка расшифровки]';
  }
}

/**
 * Сохраняет ключ чата в памяти
 * @param {number} chatId
 * @param {CryptoKey} key
 */
export function setChatKey(chatId, key) {
  chatKeys.set(chatId, key);
}

/**
 * Получает ключ чата из памяти
 * @param {number} chatId
 * @returns {CryptoKey|null}
 */
export function getChatKey(chatId) {
  return chatKeys.get(chatId) || null;
}

/**
 * Проверяет, есть ли ключ для чата
 * @param {number} chatId
 * @returns {boolean}
 */
export function hasChatKey(chatId) {
  return chatKeys.has(chatId);
}

/**
 * Удаляет ключ чата из памяти
 * @param {number} chatId
 */
export function removeChatKey(chatId) {
  chatKeys.delete(chatId);
}

/**
 * Загружает ключи чатов из localStorage
 * Вызывается при инициализации приложения
 */
export async function loadChatKeys() {
  try {
    const stored = localStorage.getItem('chat_encryption_keys');
    if (!stored) return;

    const keysMap = JSON.parse(stored);
    let hasInvalidKeys = false;

    for (const [chatIdStr, keyBase64] of Object.entries(keysMap)) {
      const chatId = parseInt(chatIdStr);
      try {
        const key = await importKey(keyBase64);
        chatKeys.set(chatId, key);
      } catch (error) {
        hasInvalidKeys = true;
      }
    }

    if (hasInvalidKeys) {
      await saveChatKeys();
    }
  } catch (error) {
    console.error('[E2E] Ошибка загрузки ключей:', error);
  }
}

/**
 * Сохраняет все ключи чатов в localStorage
 * Вызывается при добавлении нового ключа
 */
export async function saveChatKeys() {
  try {
    const keysMap = {};
    for (const [chatId, key] of chatKeys.entries()) {
      const keyBase64 = await exportKey(key);
      keysMap[chatId] = keyBase64;
    }
    localStorage.setItem('chat_encryption_keys', JSON.stringify(keysMap));
  } catch (error) {
    console.error('[E2E] Ошибка сохранения ключей:', error);
  }
}

/**
 * Шифрует файл (ArrayBuffer) с помощью AES-GCM
 * @param {ArrayBuffer} fileData - Бинарные данные файла
 * @param {CryptoKey} key - Ключ шифрования
 * @returns {Promise<{encrypted: Uint8Array, iv: Uint8Array, salt: Uint8Array}>}
 */
export async function encryptFile(fileData, key) {
  const salt = window.crypto.getRandomValues(new Uint8Array(16));
  const iv = window.crypto.getRandomValues(new Uint8Array(12));

  const encrypted = await window.crypto.subtle.encrypt(
    {
      name: 'AES-GCM',
      iv: iv
    },
    key,
    fileData
  );

  return {
    encrypted: new Uint8Array(encrypted),
    iv: iv,
    salt: salt
  };
}

/**
 * Расшифровывает файл с помощью AES-GCM
 * @param {Uint8Array} encryptedData - Зашифрованные данные
 * @param {Uint8Array} iv - IV (12 байт)
 * @param {CryptoKey} key - Ключ расшифровки
 * @returns {Promise<ArrayBuffer>}
 */
export async function decryptFile(encryptedData, iv, key) {
  const decrypted = await window.crypto.subtle.decrypt(
    {
      name: 'AES-GCM',
      iv: iv
    },
    key,
    encryptedData
  );

  return decrypted;
}

/**
 * Конвертирует Uint8Array в base64 строку
 * @param {Uint8Array} data
 * @returns {string}
 */
function uint8ArrayToBase64(data) {
  let binary = '';
  for (let i = 0; i < data.length; i++) {
    binary += String.fromCharCode(data[i]);
  }
  return btoa(binary);
}

/**
 * Конвертирует base64 строку в Uint8Array
 * @param {string} base64
 * @returns {Uint8Array}
 */
function base64ToUint8Array(base64) {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

/**
 * Шифрует файл и возвращает объект для отправки на сервер
 * @param {File} file - Файл для шифрования
 * @param {CryptoKey} key - Ключ шифрования чата
 * @returns {Promise<{filename: string, mimeType: string, encryptedData: string, iv: string, salt: string}>}
 */
export async function encryptFileForUpload(file, key) {
  const arrayBuffer = await file.arrayBuffer();

  const { encrypted, iv, salt } = await encryptFile(arrayBuffer, key);

  return {
    filename: file.name,
    mimeType: file.type || 'application/octet-stream',
    encryptedData: uint8ArrayToBase64(encrypted),
    iv: uint8ArrayToBase64(iv),
    salt: uint8ArrayToBase64(salt)
  };
}

/**
 * Расшифровывает файл из ответа сервера
 * @param {string} encryptedBase64 - Зашифрованные данные в base64
 * @param {string} ivBase64 - IV в base64
 * @param {CryptoKey} key - Ключ расшифровки
 * @returns {Promise<ArrayBuffer>}
 */
export async function decryptFileFromDownload(encryptedBase64, ivBase64, key) {
  const encryptedData = base64ToUint8Array(encryptedBase64);
  const iv = base64ToUint8Array(ivBase64);

  return await decryptFile(encryptedData, iv, key);
}

/**
 * Создает Blob из расшифрованных данных и инициирует скачивание
 * @param {ArrayBuffer} decryptedData - Расшифрованные данные
 * @param {string} filename - Имя файла
 * @param {string} mimeType - MIME тип
 */
export function downloadDecryptedFile(decryptedData, filename, mimeType) {
  const blob = new Blob([decryptedData], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
