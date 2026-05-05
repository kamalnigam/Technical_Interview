# 100 Java I/O & NIO Interview Questions & Answers

> Covers: Java I/O Streams, File I/O, NIO, NIO.2, Channels, Buffers, Selectors,
> File System Operations, Serialization, and Best Practices.

---

## SECTION 1: Java I/O Basics (Q1–Q20)

---

### Q1. What is the Java I/O API and its core abstractions?

**Answer:**
Java I/O (java.io) provides abstractions for reading and writing data.

**Core abstractions:**
- **Stream** — sequence of bytes (InputStream/OutputStream for bytes, Reader/Writer for chars)
- **Reader/Writer** — character-based I/O
- **Decorator pattern** — wrap streams to add functionality

```
InputStream          OutputStream
├── FileInputStream  ├── FileOutputStream
├── ByteArrayInputStream  ├── ByteArrayOutputStream
└── FilterInputStream └── FilterOutputStream
      ├── BufferedInputStream    ├── BufferedOutputStream
      ├── DataInputStream        ├── DataOutputStream
      └── ObjectInputStream      └── ObjectOutputStream

Reader               Writer
├── InputStreamReader  ├── OutputStreamWriter
├── FileReader         ├── FileWriter
└── BufferedReader     └── BufferedWriter
```

---

### Q2. What is the difference between InputStream/OutputStream and Reader/Writer?

**Answer:**

| | InputStream/OutputStream | Reader/Writer |
|-|--------------------------|---------------|
| Data type | Bytes (8-bit) | Characters (16-bit Unicode) |
| Use for | Binary data (images, audio) | Text data |
| Charset | Must handle manually | Charset conversion built-in |
| Key methods | `read(byte[])`, `write(byte[])` | `read(char[])`, `write(String)` |

```java
// Binary data — use streams
try (InputStream is = new FileInputStream("image.png");
     OutputStream os = new FileOutputStream("copy.png")) {
    byte[] buffer = new byte[8192];
    int bytesRead;
    while ((bytesRead = is.read(buffer)) != -1) {
        os.write(buffer, 0, bytesRead);
    }
}

// Text data — use readers/writers
try (BufferedReader br = new BufferedReader(new FileReader("text.txt"));
     BufferedWriter bw = new BufferedWriter(new FileWriter("output.txt"))) {
    String line;
    while ((line = br.readLine()) != null) {
        bw.write(line);
        bw.newLine();
    }
}
```

---

### Q3. What is the Decorator pattern in Java I/O?

**Answer:**

Java I/O uses the Decorator pattern — wrap streams to add behavior without modifying the original.

```java
// Decorating step by step
InputStream raw = new FileInputStream("data.bin");
BufferedInputStream buffered = new BufferedInputStream(raw);     // adds buffering
DataInputStream data = new DataInputStream(buffered);            // adds typed reads

data.readInt();    // reads 4 bytes as int
data.readDouble(); // reads 8 bytes as double
data.readUTF();    // reads UTF-encoded String

// Write side
OutputStream raw2 = new FileOutputStream("output.bin");
BufferedOutputStream buf = new BufferedOutputStream(raw2);   // buffering
DataOutputStream out = new DataOutputStream(buf);            // typed writes

out.writeInt(42);
out.writeDouble(3.14);
out.writeUTF("Hello");
out.flush(); // flush buffer to file

// Chain can be as long as needed
InputStream in = new GZIPInputStream(
    new BufferedInputStream(
        new FileInputStream("data.gz")));
```

---

### Q4. What is `BufferedReader` and why should you use it?

**Answer:**

`BufferedReader` wraps a `Reader` and reads a buffer at a time, dramatically reducing I/O calls.

```java
// WITHOUT buffering — one system call per char (very slow!)
FileReader fr = new FileReader("file.txt");
int ch;
while ((ch = fr.read()) != -1) { // system call every character!
    process((char) ch);
}

// WITH buffering — reads 8192 chars at a time (default buffer size)
try (BufferedReader br = new BufferedReader(new FileReader("file.txt"))) {
    // Option 1: readLine()
    String line;
    while ((line = br.readLine()) != null) {
        process(line);
    }

    // Option 2: Java 8+ lines() stream
    br.lines()
      .filter(l -> !l.isBlank())
      .forEach(System.out::println);
}

// Custom buffer size
new BufferedReader(new FileReader("large.txt"), 65536); // 64KB buffer
```

---

### Q5. How do you read a file completely to a String?

**Answer:**

```java
// Java 11+ — simplest
String content = Files.readString(Path.of("file.txt"), StandardCharsets.UTF_8);

// Java 8+ — Files.readAllBytes
byte[] bytes = Files.readAllBytes(Path.of("file.txt"));
String content = new String(bytes, StandardCharsets.UTF_8);

// Java 8+ — Files.readAllLines
List<String> lines = Files.readAllLines(Path.of("file.txt"), StandardCharsets.UTF_8);

// Java 8+ — Stream of lines
try (Stream<String> stream = Files.lines(Path.of("file.txt"))) {
    stream.forEach(System.out::println);
}

// Traditional — BufferedReader
StringBuilder sb = new StringBuilder();
try (BufferedReader br = new BufferedReader(
        new InputStreamReader(new FileInputStream("file.txt"), StandardCharsets.UTF_8))) {
    String line;
    while ((line = br.readLine()) != null) {
        sb.append(line).append(System.lineSeparator());
    }
}
```

---

### Q6. How do you write to a file?

**Answer:**

```java
// Java 11+ — writeString
Files.writeString(Path.of("file.txt"), "Hello, World!", StandardCharsets.UTF_8);

// Java 7+ — write bytes
Files.write(Path.of("file.txt"),
    "Hello".getBytes(StandardCharsets.UTF_8),
    StandardOpenOption.CREATE,
    StandardOpenOption.TRUNCATE_EXISTING);

// Append mode
Files.writeString(Path.of("log.txt"), "New log entry\n",
    StandardCharsets.UTF_8,
    StandardOpenOption.CREATE,
    StandardOpenOption.APPEND);

// Write all lines
List<String> lines = List.of("line1", "line2", "line3");
Files.write(Path.of("lines.txt"), lines, StandardCharsets.UTF_8);

// BufferedWriter — for multiple writes
try (BufferedWriter bw = Files.newBufferedWriter(
        Path.of("output.txt"), StandardCharsets.UTF_8)) {
    for (String item : items) {
        bw.write(item);
        bw.newLine();
    }
}

// PrintWriter — println convenience
try (PrintWriter pw = new PrintWriter(new BufferedWriter(
        new FileWriter("output.txt")))) {
    pw.println("Hello");
    pw.printf("Value: %d%n", 42);
}
```

---

### Q7. What is `System.in`, `System.out`, `System.err`?

**Answer:**

```java
// System.in — InputStream for keyboard/stdin
Scanner scanner = new Scanner(System.in);
String input = scanner.nextLine();

BufferedReader br = new BufferedReader(new InputStreamReader(System.in));
String line = br.readLine();

// System.out — PrintStream for stdout
System.out.println("Hello");           // with newline
System.out.print("No newline");        // without newline
System.out.printf("Value: %d%n", 42); // formatted

// System.err — PrintStream for stderr (error output)
System.err.println("Error occurred!");

// Redirect to file
PrintStream fileOut = new PrintStream(new FileOutputStream("output.txt"));
System.setOut(fileOut);  // redirect stdout to file
System.out.println("This goes to file");

// Redirect stdin for testing
InputStream input = new ByteArrayInputStream("test input\n".getBytes());
System.setIn(input);
```

---

### Q8. What is `ObjectInputStream` and `ObjectOutputStream`?

**Answer:**

Used for **serialization** — converting objects to/from byte streams.

```java
class Person implements Serializable {
    private static final long serialVersionUID = 1L;
    String name;
    int age;
    Person(String n, int a) { name = n; age = a; }
}

// Serializing (writing object to file)
try (ObjectOutputStream oos = new ObjectOutputStream(
        new BufferedOutputStream(new FileOutputStream("person.ser")))) {
    oos.writeObject(new Person("Alice", 30));
    oos.writeObject(new Person("Bob", 25));
}

// Deserializing (reading object from file)
try (ObjectInputStream ois = new ObjectInputStream(
        new BufferedInputStream(new FileInputStream("person.ser")))) {
    Person p1 = (Person) ois.readObject();
    Person p2 = (Person) ois.readObject();
    System.out.println(p1.name + ", " + p1.age); // Alice, 30
}
```

---

### Q9. What is `DataInputStream` and `DataOutputStream`?

**Answer:**

For reading/writing Java primitive types in a portable binary format.

```java
// Write binary data
try (DataOutputStream dos = new DataOutputStream(
        new BufferedOutputStream(new FileOutputStream("data.bin")))) {
    dos.writeInt(42);           // 4 bytes
    dos.writeDouble(3.14);      // 8 bytes
    dos.writeBoolean(true);     // 1 byte
    dos.writeUTF("Hello");      // 2 + length bytes (modified UTF-8)
    dos.writeLong(12345678901L); // 8 bytes
}

// Read binary data (same order!)
try (DataInputStream dis = new DataInputStream(
        new BufferedInputStream(new FileInputStream("data.bin")))) {
    int i = dis.readInt();         // 42
    double d = dis.readDouble();   // 3.14
    boolean b = dis.readBoolean(); // true
    String s = dis.readUTF();      // "Hello"
    long l = dis.readLong();       // 12345678901L
}
```

---

### Q10. What is `RandomAccessFile`?

**Answer:**

Allows reading and writing at arbitrary positions in a file.

```java
// Open for read+write
try (RandomAccessFile raf = new RandomAccessFile("data.bin", "rw")) {
    // Write at position 0
    raf.writeInt(100);
    raf.writeInt(200);
    raf.writeInt(300);

    // Seek and read
    raf.seek(4); // move to byte 4 (second int)
    int value = raf.readInt(); // 200

    // Seek and overwrite
    raf.seek(0); // back to start
    raf.writeInt(999); // overwrites 100 with 999

    // Get current position
    long position = raf.getFilePointer(); // 4

    // Get file size
    long size = raf.length();
}

// Use cases:
// - Database files with fixed-size records
// - Indexed binary files
// - Log file tail access
```

---

### Q11. What is `ByteArrayInputStream` and `ByteArrayOutputStream`?

**Answer:**

In-memory streams that work with byte arrays — useful for testing and in-memory processing.

```java
// ByteArrayOutputStream — write to byte array
ByteArrayOutputStream baos = new ByteArrayOutputStream();
try (DataOutputStream dos = new DataOutputStream(baos)) {
    dos.writeInt(42);
    dos.writeUTF("Hello");
}
byte[] bytes = baos.toByteArray(); // get the bytes

// ByteArrayInputStream — read from byte array
try (DataInputStream dis = new DataInputStream(
        new ByteArrayInputStream(bytes))) {
    int i = dis.readInt();   // 42
    String s = dis.readUTF(); // "Hello"
}

// Use case: serializing to byte array
ByteArrayOutputStream bos = new ByteArrayOutputStream();
try (ObjectOutputStream oos = new ObjectOutputStream(bos)) {
    oos.writeObject(myObject);
}
byte[] serialized = bos.toByteArray();

// Reading back
ObjectInputStream ois = new ObjectInputStream(
    new ByteArrayInputStream(serialized));
Object restored = ois.readObject();
```

---

### Q12. What is `PrintWriter` vs `PrintStream`?

**Answer:**

```java
// PrintStream — byte-oriented, used for System.out
// PrintWriter — character-oriented, better for text output

// PrintWriter — prefer for text
try (PrintWriter pw = new PrintWriter(
        new BufferedWriter(new FileWriter("output.txt")))) {
    pw.println("Hello, World!");           // println
    pw.printf("Name: %s, Age: %d%n", "Alice", 30); // printf
    pw.format("%.2f%n", 3.14159);          // format
    // No auto-flush by default — must close or flush
}

// Auto-flush PrintWriter (flushes after every println)
PrintWriter autoFlush = new PrintWriter(new FileWriter("log.txt"), true);
autoFlush.println("This auto-flushes");

// PrintStream — byte-oriented (what System.out uses)
PrintStream ps = new PrintStream(new FileOutputStream("bytes.txt"), true, "UTF-8");
ps.println("Hello"); // works but byte-oriented
```

---

### Q13. What is `SequenceInputStream`?

**Answer:**

Concatenates multiple InputStreams — reading them one after another.

```java
// Concatenate multiple streams
InputStream s1 = new FileInputStream("part1.txt");
InputStream s2 = new FileInputStream("part2.txt");
InputStream s3 = new FileInputStream("part3.txt");

// Combine two
SequenceInputStream combined = new SequenceInputStream(s1, s2);

// Multiple streams via Enumeration
Enumeration<InputStream> streams = Collections.enumeration(
    Arrays.asList(s1, s2, s3)
);
SequenceInputStream all = new SequenceInputStream(streams);

// Read from combined stream as one
try (BufferedReader br = new BufferedReader(
        new InputStreamReader(all, StandardCharsets.UTF_8))) {
    br.lines().forEach(System.out::println);
}
```

---

### Q14. What is `PipedInputStream` and `PipedOutputStream`?

**Answer:**

Allows communication between two threads via a pipe.

```java
PipedOutputStream pos = new PipedOutputStream();
PipedInputStream pis = new PipedInputStream(pos); // connect the pipe

// Producer thread
Thread producer = new Thread(() -> {
    try (PrintWriter pw = new PrintWriter(new OutputStreamWriter(pos))) {
        for (int i = 0; i < 10; i++) {
            pw.println("Line " + i);
        }
    } catch (IOException e) { e.printStackTrace(); }
});

// Consumer thread
Thread consumer = new Thread(() -> {
    try (BufferedReader br = new BufferedReader(
            new InputStreamReader(pis))) {
        String line;
        while ((line = br.readLine()) != null) {
            System.out.println("Received: " + line);
        }
    } catch (IOException e) { e.printStackTrace(); }
});

producer.start();
consumer.start();
```

---

### Q15. What is `StreamTokenizer`?

**Answer:**

Parses an input stream into tokens — useful for simple text parsing.

```java
StreamTokenizer st = new StreamTokenizer(new BufferedReader(
    new FileReader("data.txt")));

st.eolIsSignificant(true);   // end-of-line is significant
st.commentChar('#');          // # starts comments
st.quoteChar('"');            // " is quote character

while (st.nextToken() != StreamTokenizer.TT_EOF) {
    switch (st.ttype) {
        case StreamTokenizer.TT_WORD:
            System.out.println("Word: " + st.sval);
            break;
        case StreamTokenizer.TT_NUMBER:
            System.out.println("Number: " + st.nval);
            break;
        case StreamTokenizer.TT_EOL:
            System.out.println("End of line");
            break;
        default:
            System.out.println("Char: " + (char) st.ttype);
    }
}
```

---

### Q16. What is resource management with try-with-resources?

**Answer:**

```java
// Java 7+ — automatic resource management
try (InputStream is = new FileInputStream("input.txt");
     OutputStream os = new FileOutputStream("output.txt")) {
    // resources auto-closed at end of block
    byte[] buf = new byte[8192];
    int n;
    while ((n = is.read(buf)) != -1) os.write(buf, 0, n);
} // is.close() and os.close() called automatically

// Multiple resources closed in REVERSE declaration order
try (Connection conn = ds.getConnection();
     PreparedStatement ps = conn.prepareStatement(sql);
     ResultSet rs = ps.executeQuery()) {
    // rs closed first, then ps, then conn
}

// Pre-existing resource
FileInputStream fis = new FileInputStream("data.txt");
try (fis) { // Java 9+ — use existing final/effectively final resource
    fis.read();
}

// Custom AutoCloseable
class MyResource implements AutoCloseable {
    public void close() { System.out.println("Closed!"); }
}
try (MyResource r = new MyResource()) {
    // use r
} // "Closed!" printed
```

---

### Q17. What is `Scanner` and how does it differ from `BufferedReader`?

**Answer:**

```java
// Scanner — tokenizer for parsing typed input
Scanner sc = new Scanner(System.in);
int n = sc.nextInt();        // parse as int
double d = sc.nextDouble();  // parse as double
String word = sc.next();     // next token (whitespace-delimited)
String line = sc.nextLine(); // full line

// From file
Scanner fileScanner = new Scanner(new File("data.txt"));
while (fileScanner.hasNextLine()) {
    String line = fileScanner.nextLine();
}

// BufferedReader — simple line reader (faster, lower-level)
BufferedReader br = new BufferedReader(new FileReader("data.txt"));
String line;
while ((line = br.readLine()) != null) {
    // manually parse if needed
}

// Differences:
// Scanner: tokenizes, parses types, uses regex, slower (synchronized)
// BufferedReader: just reads lines/chars, faster, no type parsing
// For competitive programming: BufferedReader + StringTokenizer is fastest
// For general use: Scanner is more convenient
```

---

### Q18. What is `Console` class?

**Answer:**

`Console` provides a way to read from and write to the console, with support for password input (no echo).

```java
Console console = System.console();
if (console == null) {
    System.out.println("No console available (e.g., running in IDE)");
    return;
}

// Read line
String name = console.readLine("Enter name: ");

// Read password (no echo!)
char[] password = console.readPassword("Enter password: ");
String pwd = new String(password);
// Clear the char array after use (security)
Arrays.fill(password, ' ');

// printf
console.printf("Hello, %s!%n", name);

// writer/reader
PrintWriter writer = console.writer();
writer.println("Output to console");
```

---

### Q19. How do you work with `System.in` for reading input?

**Answer:**

```java
// Method 1: Scanner (simplest)
Scanner sc = new Scanner(System.in, StandardCharsets.UTF_8);
String name = sc.nextLine();
int age = sc.nextInt();

// Method 2: BufferedReader (faster)
BufferedReader br = new BufferedReader(
    new InputStreamReader(System.in, StandardCharsets.UTF_8));
String line = br.readLine();

// Method 3: Console (secure for passwords)
Console console = System.console();
char[] pass = console.readPassword();

// Reading multiple lines until EOF
Scanner sc = new Scanner(System.in);
List<String> lines = new ArrayList<>();
while (sc.hasNextLine()) {
    lines.add(sc.nextLine());
}

// Reading CSV input
BufferedReader br = new BufferedReader(new InputStreamReader(System.in));
String line;
while ((line = br.readLine()) != null) {
    String[] parts = line.split(",");
    // process parts
}
```

---

### Q20. What is `GZIPInputStream` and `GZIPOutputStream`?

**Answer:**

```java
import java.util.zip.*;

// Compress to GZIP
try (GZIPOutputStream gzOut = new GZIPOutputStream(
        new BufferedOutputStream(new FileOutputStream("data.txt.gz")))) {
    gzOut.write("Hello, World!".getBytes(StandardCharsets.UTF_8));
}

// Decompress from GZIP
try (GZIPInputStream gzIn = new GZIPInputStream(
        new BufferedInputStream(new FileInputStream("data.txt.gz")))) {
    byte[] buf = gzIn.readAllBytes();
    String content = new String(buf, StandardCharsets.UTF_8);
}

// Compress a file
try (FileInputStream fis = new FileInputStream("large.txt");
     GZIPOutputStream gzos = new GZIPOutputStream(
         new FileOutputStream("large.txt.gz"))) {
    fis.transferTo(gzos); // Java 9+ — copy stream
}

// ZipInputStream for ZIP files
try (ZipInputStream zis = new ZipInputStream(
        new FileInputStream("archive.zip"))) {
    ZipEntry entry;
    while ((entry = zis.getNextEntry()) != null) {
        System.out.println("Entry: " + entry.getName());
        byte[] content = zis.readAllBytes();
    }
}
```

---

## SECTION 2: Java NIO (New I/O) (Q21–Q50)

---

### Q21. What is Java NIO and how does it differ from Java I/O?

**Answer:**

| | Java I/O (java.io) | Java NIO (java.nio) |
|-|--------------------|---------------------|
| Model | Stream-based (blocking) | Buffer-based, Channel-based |
| Blocking | Always blocking | Both blocking and non-blocking |
| Data unit | Byte/char at a time | Buffer at a time |
| Threading | One thread per connection | Multiplexing with Selectors |
| Direction | Unidirectional | Bidirectional (read & write) |

```java
// Java I/O — blocking, stream-based
try (InputStream is = new FileInputStream("file.txt")) {
    byte[] buffer = new byte[1024];
    int bytesRead = is.read(buffer); // blocks until data available
}

// Java NIO — buffer-based, can be non-blocking
try (FileChannel channel = FileChannel.open(Path.of("file.txt"))) {
    ByteBuffer buffer = ByteBuffer.allocate(1024);
    int bytesRead = channel.read(buffer); // reads into buffer
    buffer.flip(); // switch from write mode to read mode
    // process buffer
}
```

---

### Q22. What is a `Buffer` in NIO?

**Answer:**

A `Buffer` is a container for a fixed amount of primitive data. Key attributes:
- **capacity** — total elements it can hold
- **limit** — end of readable/writable region
- **position** — current read/write position
- **mark** — remembered position

```java
// Creating buffers
ByteBuffer buf = ByteBuffer.allocate(1024);       // heap buffer
ByteBuffer direct = ByteBuffer.allocateDirect(1024); // off-heap (faster I/O)
ByteBuffer wrapped = ByteBuffer.wrap(new byte[]{1,2,3}); // wrap existing array

// Write mode → Read mode
buf.put(new byte[]{1, 2, 3, 4}); // write 4 bytes
buf.flip();  // position=0, limit=4 — now ready to read

// Read
byte b = buf.get();     // reads 1 byte, position++
buf.get(new byte[3]);   // reads 3 bytes

buf.rewind();   // position=0, can re-read
buf.clear();    // position=0, limit=capacity — ready to write again
buf.compact();  // copy unread bytes to front, ready to continue writing

// Buffer state
buf.position(); // current position
buf.limit();    // end of data
buf.remaining(); // limit - position = bytes available to read/write
buf.hasRemaining(); // remaining() > 0
```

---

### Q23. What are the different Buffer types?

**Answer:**

```java
// Typed buffers
ByteBuffer byteBuffer = ByteBuffer.allocate(128);
CharBuffer charBuffer = CharBuffer.allocate(64);
IntBuffer intBuffer = IntBuffer.allocate(32);
LongBuffer longBuffer = LongBuffer.allocate(16);
FloatBuffer floatBuffer = FloatBuffer.allocate(32);
DoubleBuffer doubleBuffer = DoubleBuffer.allocate(16);
ShortBuffer shortBuffer = ShortBuffer.allocate(32);

// ByteBuffer as views (shared backing buffer)
ByteBuffer bytes = ByteBuffer.allocate(100);
IntBuffer ints = bytes.asIntBuffer();    // views same memory as ints
LongBuffer longs = bytes.asLongBuffer(); // views same memory as longs

// Direct vs Heap buffer
ByteBuffer heap = ByteBuffer.allocate(1024);           // GC-managed heap
ByteBuffer direct = ByteBuffer.allocateDirect(1024);   // off-heap

// Direct buffers:
// Pros: faster I/O (no kernel-to-user copy), native memory
// Cons: slower allocation, not GC-managed, harder to debug
```

---

### Q24. What is a `Channel` in NIO?

**Answer:**

Channels represent open connections to I/O devices. Unlike streams, they are bidirectional.

```java
// File channel
try (FileChannel fc = FileChannel.open(
        Path.of("file.txt"),
        StandardOpenOption.READ,
        StandardOpenOption.WRITE)) {

    // Read
    ByteBuffer buf = ByteBuffer.allocate(1024);
    fc.read(buf);
    buf.flip();

    // Write at specific position
    fc.write(ByteBuffer.wrap("Hello".getBytes()), 100);

    // Get/set position
    fc.position(0); // seek to beginning
    long size = fc.size();

    // Memory-mapped file
    MappedByteBuffer mmap = fc.map(
        FileChannel.MapMode.READ_WRITE, 0, fc.size());
}

// Socket channels
SocketChannel sc = SocketChannel.open(
    new InetSocketAddress("localhost", 8080));

// Server socket channel
ServerSocketChannel ssc = ServerSocketChannel.open();
ssc.bind(new InetSocketAddress(8080));
SocketChannel client = ssc.accept();
```

---

### Q25. What is a `Selector` and how does it enable multiplexing?

**Answer:**

A `Selector` allows one thread to monitor multiple channels for events (read-ready, write-ready, connection-ready).

```java
// Create selector
Selector selector = Selector.open();

// Register channels (must be non-blocking)
ServerSocketChannel serverChannel = ServerSocketChannel.open();
serverChannel.configureBlocking(false);
serverChannel.bind(new InetSocketAddress(8080));
serverChannel.register(selector, SelectionKey.OP_ACCEPT);

// Event loop
while (true) {
    selector.select(); // block until at least one channel ready

    Set<SelectionKey> keys = selector.selectedKeys();
    Iterator<SelectionKey> it = keys.iterator();

    while (it.hasNext()) {
        SelectionKey key = it.next();
        it.remove(); // must remove from iterator

        if (key.isAcceptable()) {
            // New connection
            ServerSocketChannel server = (ServerSocketChannel) key.channel();
            SocketChannel client = server.accept();
            client.configureBlocking(false);
            client.register(selector, SelectionKey.OP_READ);
        } else if (key.isReadable()) {
            // Data available to read
            SocketChannel client = (SocketChannel) key.channel();
            ByteBuffer buf = ByteBuffer.allocate(256);
            client.read(buf);
            // process buf
        }
    }
}
```

---

### Q26. What is memory-mapped file I/O?

**Answer:**

Memory-mapped files map a file directly into memory — extremely fast for random access to large files.

```java
try (FileChannel fc = FileChannel.open(Path.of("large.bin"),
        StandardOpenOption.READ, StandardOpenOption.WRITE)) {

    // Map entire file to memory
    MappedByteBuffer mmap = fc.map(
        FileChannel.MapMode.READ_WRITE,  // mode
        0,                               // starting position
        fc.size()                        // length
    );

    // Read/write like a buffer — backed by file!
    mmap.put(0, (byte) 'H');     // write at position 0
    byte b = mmap.get(1000);     // read at position 1000

    // Changes reflect in file immediately (OS-dependent timing)
    mmap.force(); // flush to disk explicitly

    // Map a portion (for large files)
    int chunkSize = 1024 * 1024; // 1MB chunks
    for (long offset = 0; offset < fc.size(); offset += chunkSize) {
        long length = Math.min(chunkSize, fc.size() - offset);
        MappedByteBuffer chunk = fc.map(FileChannel.MapMode.READ_ONLY, offset, length);
        // process chunk
    }
}
```

---

### Q27. What is `FileChannel.transferTo()` and `transferFrom()`?

**Answer:**

Zero-copy file transfer — transfers data between channels without copying to user space.

```java
// Copy file using transferTo — very efficient
try (FileChannel source = FileChannel.open(Path.of("source.txt"), StandardOpenOption.READ);
     FileChannel dest = FileChannel.open(Path.of("dest.txt"),
         StandardOpenOption.CREATE, StandardOpenOption.WRITE)) {

    long transferred = source.transferTo(0, source.size(), dest);
    System.out.println("Transferred: " + transferred + " bytes");
}

// transferFrom
try (FileChannel dest = FileChannel.open(Path.of("dest.txt"),
        StandardOpenOption.CREATE, StandardOpenOption.WRITE)) {
    FileChannel source = FileChannel.open(Path.of("source.txt"));
    dest.transferFrom(source, 0, source.size());
}

// These use OS-level zero-copy (sendfile on Linux, DMA on others)
// Much faster than buffered read/write for large files
```

---

### Q28. What is the difference between blocking and non-blocking NIO?

**Answer:**

```java
// BLOCKING NIO (default)
SocketChannel channel = SocketChannel.open(new InetSocketAddress("host", 80));
// channel.configureBlocking(true); // default

ByteBuffer buf = ByteBuffer.allocate(1024);
channel.read(buf); // BLOCKS until data available (like regular I/O)

// NON-BLOCKING NIO
SocketChannel channel = SocketChannel.open();
channel.configureBlocking(false);
channel.connect(new InetSocketAddress("host", 80));

ByteBuffer buf = ByteBuffer.allocate(1024);
int bytesRead = channel.read(buf); // returns immediately
if (bytesRead == 0) {
    // no data yet — do other work
}
if (bytesRead == -1) {
    // connection closed
    channel.close();
}

// Non-blocking + Selector = event-driven, scalable I/O
// Handle thousands of connections with single thread
```

---

### Q29. What is `AsynchronousFileChannel`?

**Answer:**

Allows truly asynchronous file I/O without blocking any thread.

```java
import java.nio.channels.AsynchronousFileChannel;

// Open async channel
AsynchronousFileChannel asyncChannel = AsynchronousFileChannel.open(
    Path.of("large.txt"),
    StandardOpenOption.READ
);

// Read asynchronously — callback style
ByteBuffer buffer = ByteBuffer.allocate(1024);
asyncChannel.read(buffer, 0, null, new CompletionHandler<Integer, Void>() {
    @Override
    public void completed(Integer bytesRead, Void attachment) {
        buffer.flip();
        byte[] data = new byte[buffer.remaining()];
        buffer.get(data);
        System.out.println("Read: " + new String(data));
    }

    @Override
    public void failed(Throwable exc, Void attachment) {
        exc.printStackTrace();
    }
});

// Future style (blocking wait)
Future<Integer> future = asyncChannel.read(buffer, 0);
Integer bytesRead = future.get(); // blocks until done
```

---

### Q30. What is `Pipe` in NIO?

**Answer:**

NIO `Pipe` provides a one-way channel connection between two threads.

```java
Pipe pipe = Pipe.open();

// Sink channel — write side
Pipe.SinkChannel sink = pipe.sink();
ByteBuffer writeBuffer = ByteBuffer.allocate(64);
writeBuffer.put("Hello from producer".getBytes());
writeBuffer.flip();
sink.write(writeBuffer);

// Source channel — read side
Pipe.SourceChannel source = pipe.source();
ByteBuffer readBuffer = ByteBuffer.allocate(64);
source.read(readBuffer);
readBuffer.flip();
byte[] bytes = new byte[readBuffer.remaining()];
readBuffer.get(bytes);
System.out.println(new String(bytes)); // "Hello from producer"

// Non-blocking pipe
source.configureBlocking(false);
```

---

## SECTION 3: NIO.2 (Java 7+) — File System API (Q31–Q60)

---

### Q31. What is NIO.2 and the Path API?

**Answer:**

NIO.2 (Java 7, `java.nio.file`) provides a modern file system API replacing `java.io.File`.

```java
// Creating Path objects
Path path1 = Path.of("/home/user/file.txt");       // Java 11+
Path path2 = Paths.get("/home/user/file.txt");     // Java 7+
Path path3 = Paths.get("home", "user", "file.txt"); // from parts
Path path4 = Path.of("relative", "path.txt");       // relative path

// Path operations
Path path = Path.of("/home/user/docs/report.txt");
path.getFileName();     // report.txt
path.getParent();       // /home/user/docs
path.getRoot();         // /
path.getNameCount();    // 4
path.getName(0);        // home
path.subpath(0, 2);     // home/user

// Resolving paths
Path base = Path.of("/home/user");
Path resolved = base.resolve("docs/report.txt");  // /home/user/docs/report.txt
Path relative = Path.of("/home/user/docs").relativize(Path.of("/home/user/image.png"));
// ../image.png

// Normalize (remove . and ..)
Path.of("/home/user/../user/./docs").normalize(); // /home/user/docs
```

---

### Q32. What are the `Files` utility class methods?

**Answer:**

```java
Path path = Path.of("file.txt");

// Existence and type
Files.exists(path);              // does path exist?
Files.notExists(path);           // does it NOT exist?
Files.isRegularFile(path);       // regular file?
Files.isDirectory(path);         // directory?
Files.isSymbolicLink(path);      // symlink?
Files.isReadable(path);          // readable?
Files.isWritable(path);          // writable?
Files.isExecutable(path);        // executable?

// Properties
Files.size(path);                // file size in bytes
Files.getLastModifiedTime(path); // last modified
Files.getOwner(path);            // file owner
Files.isHidden(path);            // hidden file?

// Content operations
Files.readAllBytes(path);        // read all bytes
Files.readAllLines(path);        // read all lines
Files.readString(path);          // read as string (Java 11+)
Files.write(path, bytes);        // write bytes
Files.writeString(path, text);   // write string (Java 11+)
Files.lines(path);               // stream of lines (lazy)
```

---

### Q33. How do you create, copy, move, and delete files with NIO.2?

**Answer:**

```java
// Create
Files.createFile(Path.of("new.txt"));           // create file
Files.createDirectory(Path.of("mydir"));        // create directory
Files.createDirectories(Path.of("a/b/c/d"));   // create all missing parent dirs
Files.createTempFile("prefix", ".tmp");          // temp file
Files.createTempDirectory("mytemp");             // temp directory

// Copy
Files.copy(Path.of("source.txt"), Path.of("dest.txt")); // fails if dest exists
Files.copy(src, dest, StandardCopyOption.REPLACE_EXISTING); // overwrite
Files.copy(src, dest, StandardCopyOption.COPY_ATTRIBUTES);  // with attributes

// Copy stream to file
Files.copy(inputStream, Path.of("output.txt"));

// Move / Rename
Files.move(Path.of("old.txt"), Path.of("new.txt"));
Files.move(src, dest, StandardCopyOption.REPLACE_EXISTING);
Files.move(src, dest, StandardCopyOption.ATOMIC_MOVE); // atomic rename

// Delete
Files.delete(Path.of("file.txt"));           // throws if doesn't exist
Files.deleteIfExists(Path.of("file.txt"));    // returns false if doesn't exist

// Delete directory tree
try (Stream<Path> stream = Files.walk(Path.of("dir"))) {
    stream.sorted(Comparator.reverseOrder()) // delete children first
          .forEach(p -> { try { Files.delete(p); } catch (IOException e) {} });
}
```

---

### Q34. How do you walk a directory tree?

**Answer:**

```java
// Files.walk — recursively walks entire tree
try (Stream<Path> paths = Files.walk(Path.of("/home/user"))) {
    paths.filter(Files::isRegularFile)
         .filter(p -> p.toString().endsWith(".java"))
         .forEach(System.out::println);
}

// With max depth
try (Stream<Path> paths = Files.walk(Path.of("."), 2)) { // max 2 levels
    paths.forEach(System.out::println);
}

// Files.walkFileTree — more control with FileVisitor
Files.walkFileTree(Path.of("."), new SimpleFileVisitor<Path>() {
    @Override
    public FileVisitResult visitFile(Path file, BasicFileAttributes attrs) {
        System.out.println("File: " + file);
        return FileVisitResult.CONTINUE;
    }

    @Override
    public FileVisitResult preVisitDirectory(Path dir, BasicFileAttributes attrs) {
        System.out.println("Dir: " + dir);
        return FileVisitResult.CONTINUE; // or SKIP_SUBTREE to skip
    }

    @Override
    public FileVisitResult visitFileFailed(Path file, IOException exc) {
        System.err.println("Failed: " + file + ": " + exc);
        return FileVisitResult.CONTINUE;
    }
});
```

---

### Q35. How do you list directory contents?

**Answer:**

```java
// Files.list — only immediate children (non-recursive)
try (Stream<Path> entries = Files.list(Path.of("."))) {
    entries.filter(Files::isRegularFile)
           .sorted()
           .forEach(System.out::println);
}

// Files.newDirectoryStream — for filtering
try (DirectoryStream<Path> stream = Files.newDirectoryStream(
        Path.of("."), "*.java")) { // glob pattern
    for (Path entry : stream) {
        System.out.println(entry.getFileName());
    }
}

// With filter predicate
try (DirectoryStream<Path> stream = Files.newDirectoryStream(
        Path.of("."),
        p -> Files.isRegularFile(p) && p.toString().endsWith(".txt"))) {
    for (Path p : stream) {
        System.out.println(p);
    }
}

// Java 8+ — toArray
Path[] files = Files.list(Path.of("."))
    .toArray(Path[]::new);
```

---

### Q36. What are `FileAttribute` and `BasicFileAttributes`?

**Answer:**

```java
// Reading basic attributes
BasicFileAttributes attrs = Files.readAttributes(
    Path.of("file.txt"), BasicFileAttributes.class);

attrs.size();              // file size in bytes
attrs.creationTime();      // when created
attrs.lastModifiedTime();  // last modified
attrs.lastAccessTime();    // last accessed
attrs.isRegularFile();     // is regular file?
attrs.isDirectory();       // is directory?
attrs.isSymbolicLink();    // is symlink?

// POSIX attributes (Unix/Linux)
PosixFileAttributes posix = Files.readAttributes(
    Path.of("file.txt"), PosixFileAttributes.class);
posix.owner();             // file owner
posix.group();             // file group
posix.permissions();       // Set<PosixFilePermission>

// Setting permissions
Set<PosixFilePermission> perms = PosixFilePermissions.fromString("rw-r--r--");
Files.setPosixFilePermissions(Path.of("file.txt"), perms);

// Creating file with permissions
FileAttribute<Set<PosixFilePermission>> attr =
    PosixFilePermissions.asFileAttribute(perms);
Files.createFile(Path.of("secure.txt"), attr);
```

---

### Q37. What is `WatchService` for file monitoring?

**Answer:**

```java
// Watch a directory for file changes
WatchService watcher = FileSystems.getDefault().newWatchService();

Path dir = Path.of("/home/user/docs");
dir.register(watcher,
    StandardWatchEventKinds.ENTRY_CREATE,
    StandardWatchEventKinds.ENTRY_DELETE,
    StandardWatchEventKinds.ENTRY_MODIFY);

// Poll for events
while (true) {
    WatchKey key = watcher.take(); // blocks until event

    for (WatchEvent<?> event : key.pollEvents()) {
        WatchEvent.Kind<?> kind = event.kind();

        if (kind == StandardWatchEventKinds.OVERFLOW) continue;

        WatchEvent<Path> ev = (WatchEvent<Path>) event;
        Path filename = ev.context(); // relative path of changed file

        if (kind == StandardWatchEventKinds.ENTRY_CREATE) {
            System.out.println("Created: " + dir.resolve(filename));
        } else if (kind == StandardWatchEventKinds.ENTRY_DELETE) {
            System.out.println("Deleted: " + filename);
        } else if (kind == StandardWatchEventKinds.ENTRY_MODIFY) {
            System.out.println("Modified: " + filename);
        }
    }

    boolean valid = key.reset(); // MUST reset to receive further events
    if (!valid) break; // directory inaccessible
}
```

---

### Q38. How do you use glob and regex matching with NIO.2?

**Answer:**

```java
// Glob matching
PathMatcher globMatcher = FileSystems.getDefault()
    .getPathMatcher("glob:**/*.java"); // any .java file, any depth

// Regex matching
PathMatcher regexMatcher = FileSystems.getDefault()
    .getPathMatcher("regex:.*\\.(java|xml)$"); // .java or .xml

// Find matching files
try (Stream<Path> paths = Files.walk(Path.of("src"))) {
    paths.filter(globMatcher::matches)
         .forEach(System.out::println);
}

// Glob patterns:
// * — matches any char except /
// ** — matches any char including /
// ? — matches exactly one char
// {a,b} — matches a or b
// [abc] — matches a, b, or c
// [!abc] — matches anything except a, b, c

// Examples
"glob:*.txt"       // any .txt in current dir
"glob:**/*.txt"    // any .txt anywhere
"glob:*.{txt,csv}" // .txt or .csv
"glob:[A-Z]*.java" // .java starting with uppercase

// Path.endsWith() — path component match
Path.of("/home/user/file.txt").endsWith(Path.of("file.txt")); // true
Path.of("/home/user/file.txt").endsWith(Path.of("r/file.txt")); // true
```

---

### Q39. What is the `FileSystem` API?

**Answer:**

```java
// Default filesystem
FileSystem fs = FileSystems.getDefault();
fs.getSeparator();         // "/" or "\\"
fs.getRootDirectories();   // [/, C:\, D:\, ...]
fs.supportedFileAttributeViews(); // ["basic", "posix", "unix", ...]

// ZIP filesystem — treat ZIP as a filesystem
URI zipUri = URI.create("jar:file:/path/to/archive.zip");
try (FileSystem zipFS = FileSystems.newFileSystem(
        Path.of("archive.zip"), (ClassLoader) null)) {

    // List contents
    Path root = zipFS.getPath("/");
    Files.walk(root).forEach(System.out::println);

    // Read a file inside ZIP
    String content = Files.readString(zipFS.getPath("/config.xml"));

    // Add file to ZIP
    Files.writeString(zipFS.getPath("/new.txt"), "Hello");
}

// Custom filesystem providers
// Implementations: ZipFileSystem, JimFS (in-memory), S3FileSystem
```

---

### Q40. How do you compare `File` vs `Path`?

**Answer:**

| | `java.io.File` | `java.nio.file.Path` |
|-|----------------|----------------------|
| Package | `java.io` | `java.nio.file` |
| Introduced | Java 1.0 | Java 7 |
| Immutability | Mutable | Immutable |
| Methods | Limited | Rich API |
| I/O | FileInputStream, etc. | Files class |
| Error handling | Returns boolean | Throws IOException |

```java
// File (legacy)
File file = new File("/home/user/data.txt");
boolean exists = file.exists();
boolean created = file.createNewFile(); // returns false if already exists

// Path (modern)
Path path = Path.of("/home/user/data.txt");
boolean exists2 = Files.exists(path);
try {
    Files.createFile(path); // throws if already exists
} catch (FileAlreadyExistsException e) { ... }

// Converting between them
File file2 = path.toFile();
Path path2 = file2.toPath();

// Prefer Path/Files for new code
// File is needed for legacy APIs that don't accept Path
```

---

### Q41. What is `java.nio.file.attribute` package?

**Answer:**

```java
// File attribute views
BasicFileAttributeView basic = Files.getFileAttributeView(
    path, BasicFileAttributeView.class);
basic.readAttributes();              // read all at once
basic.setTimes(lastModified, lastAccess, creation); // set times

// POSIX attributes
PosixFileAttributeView posix = Files.getFileAttributeView(
    path, PosixFileAttributeView.class);
posix.readAttributes().permissions(); // get permissions
posix.setPermissions(perms);          // set permissions
posix.setOwner(userPrincipal);        // change owner

// ACL (Access Control List) — Windows
AclFileAttributeView acl = Files.getFileAttributeView(
    path, AclFileAttributeView.class);
acl.getAcl(); // list of AclEntry

// User-defined attributes (extended attributes)
UserDefinedFileAttributeView udv = Files.getFileAttributeView(
    path, UserDefinedFileAttributeView.class);
ByteBuffer value = ByteBuffer.wrap("metadata".getBytes());
udv.write("my.attribute", value);

ByteBuffer read = ByteBuffer.allocate(udv.size("my.attribute"));
udv.read("my.attribute", read);
```

---

### Q42. How do you use `Files.find()`?

**Answer:**

```java
// Files.find — walk tree with BiPredicate<Path, BasicFileAttributes>
int maxDepth = 5;
try (Stream<Path> found = Files.find(
        Path.of("/home/user"),
        maxDepth,
        (path, attrs) ->
            attrs.isRegularFile() &&
            attrs.size() > 1024 * 1024 && // larger than 1MB
            path.toString().endsWith(".log")
    )) {
    found.forEach(System.out::println);
}

// Find recently modified files
Instant oneWeekAgo = Instant.now().minus(7, ChronoUnit.DAYS);
try (Stream<Path> found = Files.find(
        Path.of("."), 10,
        (path, attrs) -> attrs.isRegularFile() &&
                         attrs.lastModifiedTime().toInstant().isAfter(oneWeekAgo))) {
    found.sorted().forEach(System.out::println);
}
```

---

### Q43. What is the `StandardOpenOption` enum?

**Answer:**

```java
// Common options for Files.write, FileChannel.open, etc.
StandardOpenOption.READ           // open for reading
StandardOpenOption.WRITE          // open for writing
StandardOpenOption.APPEND         // append to end
StandardOpenOption.CREATE         // create if not exists
StandardOpenOption.CREATE_NEW     // fail if already exists
StandardOpenOption.TRUNCATE_EXISTING // truncate to zero on open
StandardOpenOption.DELETE_ON_CLOSE   // delete when channel closed
StandardOpenOption.SYNC           // sync content and metadata on write
StandardOpenOption.DSYNC          // sync content only on write
StandardOpenOption.SPARSE         // hint for sparse files

// Examples
FileChannel.open(path, READ);                    // read-only
FileChannel.open(path, WRITE, TRUNCATE_EXISTING, CREATE); // overwrite
FileChannel.open(path, WRITE, APPEND, CREATE);   // append

Files.write(path, data, CREATE, APPEND);        // append to file
Files.writeString(path, text, CREATE_NEW);       // fail if exists
```

---

### Q44. How do you work with symbolic links?

**Answer:**

```java
// Create symlink
Files.createSymbolicLink(
    Path.of("link.txt"),     // symlink path
    Path.of("target.txt")    // target
);

// Read symlink target
Path target = Files.readSymbolicLink(Path.of("link.txt"));

// Check if symlink
Files.isSymbolicLink(Path.of("link.txt")); // true

// Follow or not follow symlinks
Files.exists(path);                          // follows symlinks
Files.exists(path, LinkOption.NOFOLLOW_LINKS); // doesn't follow

// Real path (resolve symlinks)
Path realPath = path.toRealPath();                        // follows symlinks
Path realPath2 = path.toRealPath(LinkOption.NOFOLLOW_LINKS); // doesn't follow

// Copy symlink
Files.copy(link, target, LinkOption.NOFOLLOW_LINKS); // copy link itself
Files.copy(link, target);                             // copy link's target
```

---

### Q45. What is `FileStore`?

**Answer:**

Represents the underlying file store (filesystem partition, mount point).

```java
// Get file store for a path
FileStore store = Files.getFileStore(Path.of("/home"));

store.name();           // "data" (volume name)
store.type();           // "ext4", "NTFS", etc.
store.getTotalSpace();  // total bytes
store.getUsableSpace(); // bytes usable by JVM
store.getUnallocatedSpace(); // free bytes

// List all file stores
for (FileStore fs : FileSystems.getDefault().getFileStores()) {
    System.out.printf("%-20s %-10s %15d%n",
        fs.name(), fs.type(), fs.getTotalSpace());
}

// Check attribute support
store.supportsFileAttributeView(PosixFileAttributeView.class); // POSIX?
store.supportsFileAttributeView("acl");                         // ACL?
```

---

### Q46. How do you handle file locking?

**Answer:**

```java
try (FileChannel channel = FileChannel.open(
        Path.of("data.txt"),
        StandardOpenOption.READ,
        StandardOpenOption.WRITE)) {

    // Exclusive lock (blocking) — prevents others from reading or writing
    FileLock lock = channel.lock();

    // Exclusive lock on specific range
    FileLock rangeLock = channel.lock(0, 100, false); // exclusive, bytes 0-99

    // Shared lock — allows other shared locks but not exclusive
    FileLock sharedLock = channel.lock(0, Long.MAX_VALUE, true);

    // Try-lock — non-blocking, returns null if can't acquire
    FileLock tryLock = channel.tryLock();
    if (tryLock == null) {
        System.out.println("File locked by another process");
    }

    try {
        // work with file
    } finally {
        lock.release(); // always release!
    }
}
// Lock automatically released when channel closed
```

---

### Q47. What is `Files.probeContentType()`?

**Answer:**

```java
// Detect MIME type of a file
String mimeType = Files.probeContentType(Path.of("image.png"));
// "image/png"

Files.probeContentType(Path.of("document.pdf"));  // "application/pdf"
Files.probeContentType(Path.of("data.json"));     // "application/json"
Files.probeContentType(Path.of("video.mp4"));     // "video/mp4"
Files.probeContentType(Path.of("unknown.xyz"));   // null (unknown)

// Implementation is platform-specific
// May use file extension, magic bytes, or OS file type detection

// Alternative: Apache Tika for robust content type detection
// Tika tika = new Tika();
// String type = tika.detect(path);
```

---

### Q48. How do you read/write with `Files.newBufferedReader/Writer`?

**Answer:**

```java
// Modern way to get BufferedReader/Writer
try (BufferedReader reader = Files.newBufferedReader(
        Path.of("input.txt"), StandardCharsets.UTF_8)) {
    reader.lines()
          .map(String::trim)
          .filter(l -> !l.isEmpty())
          .forEach(System.out::println);
}

try (BufferedWriter writer = Files.newBufferedWriter(
        Path.of("output.txt"),
        StandardCharsets.UTF_8,
        StandardOpenOption.CREATE,
        StandardOpenOption.APPEND)) {
    writer.write("Line 1");
    writer.newLine();
    writer.write("Line 2");
}

// Compared to old way:
new BufferedReader(new InputStreamReader(
    new FileInputStream("file.txt"), StandardCharsets.UTF_8));
// Files.newBufferedReader handles charset, creates buffering — cleaner
```

---

### Q49. What is `Files.mismatch()` (Java 12+)?

**Answer:**

```java
// Compare two files — find first byte position where they differ
long position = Files.mismatch(Path.of("file1.txt"), Path.of("file2.txt"));

if (position == -1L) {
    System.out.println("Files are identical");
} else {
    System.out.println("Files differ at byte position: " + position);
}

// Use cases:
// - Verify file copies
// - Detect partial writes
// - Compare backups

// Efficient: reads both files in parallel, stops at first difference
// Returns -1 if identical, otherwise the offset of first difference

// Example: check if a downloaded file matches original
long diff = Files.mismatch(originalPath, downloadedPath);
if (diff != -1) throw new IOException("Download corrupted at position: " + diff);
```

---

### Q50. What is the difference between `Files.copy()` options?

**Answer:**

```java
Path src = Path.of("source.txt");
Path dst = Path.of("dest.txt");

// No options — fails if dest exists, doesn't copy attributes
Files.copy(src, dst);

// REPLACE_EXISTING — overwrite dest if exists
Files.copy(src, dst, StandardCopyOption.REPLACE_EXISTING);

// COPY_ATTRIBUTES — copy file metadata (timestamps, permissions)
Files.copy(src, dst, StandardCopyOption.COPY_ATTRIBUTES);

// ATOMIC_MOVE — for move, not copy (atomic rename)
Files.move(src, dst, StandardCopyOption.ATOMIC_MOVE);

// Combining options
Files.copy(src, dst,
    StandardCopyOption.REPLACE_EXISTING,
    StandardCopyOption.COPY_ATTRIBUTES);

// Copy from stream to file
try (InputStream is = new URL("https://example.com/file").openStream()) {
    Files.copy(is, Path.of("downloaded.txt"), StandardCopyOption.REPLACE_EXISTING);
}

// Copy file to stream
try (OutputStream os = new FileOutputStream("output.txt")) {
    Files.copy(Path.of("input.txt"), os);
}
```

---

## SECTION 4: NIO Channels & Buffers Advanced (Q51–Q70)

---

### Q51. What is `ScatterGather I/O`?

**Answer:**

Scatter/Gather allows reading into multiple buffers or writing from multiple buffers in a single call.

```java
// Scatter — read into multiple buffers
ByteBuffer header = ByteBuffer.allocate(128);   // first buffer: header
ByteBuffer body = ByteBuffer.allocate(1024);    // second buffer: body
ByteBuffer footer = ByteBuffer.allocate(32);    // third buffer: footer

try (FileChannel fc = FileChannel.open(Path.of("file.bin"))) {
    // Single call reads into all buffers in order
    long bytesRead = fc.read(new ByteBuffer[]{header, body, footer});
}

// Gather — write from multiple buffers
ByteBuffer buf1 = ByteBuffer.wrap("HEADER".getBytes());
ByteBuffer buf2 = ByteBuffer.wrap("BODY CONTENT".getBytes());
ByteBuffer buf3 = ByteBuffer.wrap("FOOTER".getBytes());

try (FileChannel fc = FileChannel.open(Path.of("output.bin"),
        StandardOpenOption.WRITE, StandardOpenOption.CREATE)) {
    fc.write(new ByteBuffer[]{buf1, buf2, buf3}); // writes all in sequence
}

// Useful for: protocol parsing where header/body/footer are separate
```

---

### Q52. How does `ByteBuffer` byte order work?

**Answer:**

```java
ByteBuffer buf = ByteBuffer.allocate(8);

// Default: BIG_ENDIAN (network byte order)
buf.order();                     // BIG_ENDIAN
buf.putInt(0x01020304);          // bytes: 01 02 03 04
buf.flip();
buf.getInt();                    // 0x01020304

// LITTLE_ENDIAN (x86 native)
buf.clear();
buf.order(ByteOrder.LITTLE_ENDIAN);
buf.putInt(0x01020304);          // bytes: 04 03 02 01
buf.flip();
buf.getInt();                    // 0x01020304 (correctly reads as little-endian)

// Native byte order
ByteOrder nativeOrder = ByteOrder.nativeOrder();

// Direct buffers use native order for performance
ByteBuffer direct = ByteBuffer.allocateDirect(8);
direct.order(ByteOrder.nativeOrder());
```

---

### Q53. What is `CharBuffer` and how does encoding/decoding work?

**Answer:**

```java
// Encoding: CharBuffer → ByteBuffer
CharBuffer chars = CharBuffer.wrap("Hello, 世界");
Charset charset = StandardCharsets.UTF_8;
CharsetEncoder encoder = charset.newEncoder();
ByteBuffer encoded = encoder.encode(chars);

// Decoding: ByteBuffer → CharBuffer
ByteBuffer bytes = ByteBuffer.wrap("Hello".getBytes(StandardCharsets.UTF_8));
CharsetDecoder decoder = charset.newDecoder();
CharBuffer decoded = decoder.decode(bytes);

// Configure encoding behavior
encoder.onMalformedInput(CodingErrorAction.REPLACE);
encoder.onUnmappableCharacter(CodingErrorAction.REPLACE);
encoder.replaceWith(new byte[]{'?'}); // replace unmappable with ?

// Simple conversion (no streaming)
ByteBuffer utf8 = charset.encode("Hello");
CharBuffer text = charset.decode(utf8);

// Using InputStreamReader for streaming decode
InputStreamReader reader = new InputStreamReader(
    new FileInputStream("file.txt"), StandardCharsets.UTF_8);
// wraps byte stream with charset decoder
```

---

### Q54. What is a `MappedByteBuffer`?

**Answer:**

A `MappedByteBuffer` maps a file region directly into memory — file reads/writes map to memory reads/writes.

```java
try (FileChannel fc = FileChannel.open(Path.of("large.dat"),
        StandardOpenOption.READ, StandardOpenOption.WRITE)) {

    // Map 1GB region
    MappedByteBuffer mmap = fc.map(
        FileChannel.MapMode.READ_WRITE, // can read and write
        0,                              // start position
        fc.size()                       // number of bytes
    );

    // Read/write like buffer — backed by file
    int value = mmap.getInt(1000);      // read 4 bytes at offset 1000
    mmap.putInt(2000, 42);              // write 4 bytes at offset 2000

    // Access is page-fault based — OS loads pages on demand
    mmap.isLoaded(); // are all pages loaded?
    mmap.load();     // pre-load all pages into memory
    mmap.force();    // flush changes to disk

    // Mapping modes:
    // READ_ONLY — cannot write (throws ReadOnlyBufferException)
    // READ_WRITE — can read and write, changes visible to other mappers
    // PRIVATE — copy-on-write, changes not visible to others or file
}
```

---

### Q55. What is the difference between heap and direct buffers?

**Answer:**

| | Heap Buffer | Direct Buffer |
|-|-------------|---------------|
| Location | JVM heap | Native memory |
| Allocation | Fast | Slow |
| GC | Yes | No (handled by OS) |
| I/O speed | Slower (extra copy) | Faster (zero-copy) |
| Max size | Limited by heap | Limited by native memory |
| Creation | `ByteBuffer.allocate()` | `ByteBuffer.allocateDirect()` |

```java
// Heap buffer — fast to create, GC managed
ByteBuffer heap = ByteBuffer.allocate(1024);

// Direct buffer — slower to create, no GC, faster for I/O
ByteBuffer direct = ByteBuffer.allocateDirect(1024);

// For I/O: JVM automatically creates temporary direct buffer for heap buffers
// Direct buffer skips this step

// When to use direct:
// - Long-lived buffers used frequently for I/O
// - Large data amounts
// Use heap when: short-lived, small data, many small buffers

// Checking
heap.isDirect();   // false
direct.isDirect(); // true
```

---

### Q56. How does NIO support network I/O?

**Answer:**

```java
// TCP client
try (SocketChannel client = SocketChannel.open()) {
    client.connect(new InetSocketAddress("localhost", 8080));

    // Send data
    ByteBuffer msg = ByteBuffer.wrap("Hello Server".getBytes());
    client.write(msg);

    // Receive response
    ByteBuffer response = ByteBuffer.allocate(1024);
    client.read(response);
    response.flip();
    String resp = StandardCharsets.UTF_8.decode(response).toString();
}

// TCP server (blocking)
try (ServerSocketChannel server = ServerSocketChannel.open()) {
    server.bind(new InetSocketAddress(8080));
    while (true) {
        SocketChannel client = server.accept();
        // Handle client in new thread
        new Thread(() -> handleClient(client)).start();
    }
}

// UDP
DatagramChannel udp = DatagramChannel.open();
udp.bind(new InetSocketAddress(9090));
ByteBuffer buf = ByteBuffer.allocate(1024);
SocketAddress sender = udp.receive(buf); // receive datagram
buf.flip();
udp.send(ByteBuffer.wrap("ACK".getBytes()), sender); // send response
```

---

### Q57. What is the `AsynchronousSocketChannel`?

**Answer:**

```java
// Async TCP client
AsynchronousSocketChannel client = AsynchronousSocketChannel.open();
client.connect(
    new InetSocketAddress("localhost", 8080),
    null, // attachment
    new CompletionHandler<Void, Void>() {
        @Override
        public void completed(Void result, Void attachment) {
            // Connected! Now send data
            ByteBuffer msg = ByteBuffer.wrap("Hello".getBytes());
            client.write(msg, null, new CompletionHandler<Integer, Void>() {
                @Override
                public void completed(Integer bytesWritten, Void a) {
                    System.out.println("Sent: " + bytesWritten + " bytes");
                }
                @Override
                public void failed(Throwable exc, Void a) { exc.printStackTrace(); }
            });
        }
        @Override
        public void failed(Throwable exc, Void attachment) { exc.printStackTrace(); }
    }
);

// Future style
Future<Void> connectFuture = client.connect(new InetSocketAddress("host", 80));
connectFuture.get(5, TimeUnit.SECONDS); // wait up to 5 seconds
```

---

### Q58. What is `java.nio.file.Files.copy()` with streams?

**Answer:**

```java
// Copy InputStream to file
try (InputStream is = new URL("https://example.com/file.zip").openStream()) {
    long bytes = Files.copy(is, Path.of("downloaded.zip"));
    System.out.println("Downloaded: " + bytes + " bytes");
}

// Copy file to OutputStream
try (OutputStream os = new HttpURLConnection(...).getOutputStream()) {
    long bytes = Files.copy(Path.of("upload.txt"), os);
}

// Copy between streams (Java 9+)
try (InputStream is = new FileInputStream("src.txt");
     OutputStream os = new FileOutputStream("dst.txt")) {
    long bytes = is.transferTo(os); // Java 9+ method on InputStream
}

// This is more efficient than manual byte copying
// Uses NIO channels under the hood when possible
```

---

### Q59. What is the `java.nio.file.spi` package?

**Answer:**

Service Provider Interface for custom file system implementations.

```java
// Custom FileSystemProvider
// Extend java.nio.file.spi.FileSystemProvider to create:
// - In-memory filesystems (JimFS)
// - S3 filesystems
// - ZIP/JAR filesystems (built-in)
// - FTP filesystems

// Built-in: ZIP/JAR filesystem
URI jarUri = URI.create("jar:" + Path.of("lib.jar").toUri());
try (FileSystem zipFs = FileSystems.newFileSystem(jarUri, Map.of())) {
    Files.list(zipFs.getPath("/"))
         .forEach(System.out::println);
}

// JimFS (in-memory, for testing)
// FileSystem memFs = Jimfs.newFileSystem(Configuration.unix());
// Path memPath = memFs.getPath("/test.txt");
// Files.writeString(memPath, "in memory!");
```

---

### Q60. What are the NIO.2 best practices?

**Answer:**

```java
// 1. Use Path/Files instead of File for new code
Path path = Path.of("file.txt");        // ✓
File file = new File("file.txt");       // legacy

// 2. Always specify charset
Files.readString(path, StandardCharsets.UTF_8); // ✓
Files.readString(path);                          // default charset

// 3. Use try-with-resources for streams
try (Stream<Path> paths = Files.walk(dir)) { ... }    // ✓
Stream<Path> paths = Files.walk(dir);                 // must close manually!

// 4. Use Files.newBufferedReader/Writer for text I/O
try (BufferedReader br = Files.newBufferedReader(path)) { ... } // ✓

// 5. Pre-size ByteBuffers when possible
ByteBuffer buf = ByteBuffer.allocate((int) Files.size(path)); // ✓

// 6. Use direct buffers for large, long-lived I/O
ByteBuffer direct = ByteBuffer.allocateDirect(64 * 1024); // ✓

// 7. Prefer Files.copy() for file copying (uses OS optimization)
Files.copy(src, dst, StandardCopyOption.REPLACE_EXISTING); // ✓

// 8. Use Files.move() with ATOMIC_MOVE for safe file replacement
Files.move(tmpFile, targetFile, StandardCopyOption.ATOMIC_MOVE); // ✓
```

---

## SECTION 5: Advanced I/O Topics (Q61–Q80)

---

### Q61. What is Java Serialization?

**Answer:**

```java
// Make class serializable
class Employee implements Serializable {
    private static final long serialVersionUID = 1L;

    String name;
    int salary;
    transient String password; // NOT serialized

    // Custom serialization
    private void writeObject(ObjectOutputStream oos) throws IOException {
        oos.defaultWriteObject();
        oos.writeObject(encrypt(password)); // encrypt before serializing
    }

    private void readObject(ObjectInputStream ois)
            throws IOException, ClassNotFoundException {
        ois.defaultReadObject();
        password = decrypt((String) ois.readObject());
    }
}

// Serialize
try (ObjectOutputStream oos = new ObjectOutputStream(
        new FileOutputStream("emp.ser"))) {
    oos.writeObject(new Employee());
}

// Deserialize
try (ObjectInputStream ois = new ObjectInputStream(
        new FileInputStream("emp.ser"))) {
    Employee emp = (Employee) ois.readObject();
}
```

---

### Q62. What is `Externalizable`?

**Answer:**

`Externalizable` gives full control over serialization — you implement `writeExternal()` and `readExternal()` completely.

```java
class Person implements Externalizable {
    String name;
    int age;

    // REQUIRED: no-arg constructor (used for deserialization)
    public Person() { }

    Person(String n, int a) { name = n; age = a; }

    @Override
    public void writeExternal(ObjectOutput out) throws IOException {
        out.writeUTF(name);   // write what you need
        out.writeInt(age);    // in the order you choose
    }

    @Override
    public void readExternal(ObjectInput in) throws IOException, ClassNotFoundException {
        name = in.readUTF();  // read in SAME ORDER as written
        age = in.readInt();
    }
}

// Serialization/deserialization works same as Serializable
// But faster and more compact — no default serialization overhead
// Use when performance matters or you need exact control
```

---

### Q63. What is `serialVersionUID` and why is it important?

**Answer:**

```java
class MyClass implements Serializable {
    // Explicitly declare to control compatibility
    private static final long serialVersionUID = 1L;
    String name;
}

// If serialVersionUID is NOT declared:
// Java auto-generates one based on class structure
// Any change to class (add field, change method) changes the UID
// Old serialized data can't be deserialized → InvalidClassException

// If serialVersionUID IS declared:
// You control when compatibility breaks
// Add fields with defaults — still compatible
// Rename fields — usually incompatible

// Example: version evolution
class MyClass_v1 implements Serializable {
    private static final long serialVersionUID = 1L;
    String name;
}

class MyClass_v2 implements Serializable {
    private static final long serialVersionUID = 1L; // SAME — compatible!
    String name;
    int age = 0; // new field with default — old serialized data still loads
}

// Generate with: serialver MyClass
```

---

### Q64. What are alternatives to Java Serialization?

**Answer:**

Java serialization has many issues (security, performance, fragility). Alternatives:

```java
// 1. JSON — Jackson, Gson
ObjectMapper mapper = new ObjectMapper();
String json = mapper.writeValueAsString(person); // serialize
Person p = mapper.readValue(json, Person.class);  // deserialize

// 2. Protocol Buffers (Protobuf) — Google's binary format
// Very efficient, cross-language
// Define schema in .proto file, generate Java classes

// 3. Kryo — fast binary serialization
Kryo kryo = new Kryo();
Output output = new Output(new FileOutputStream("file.bin"));
kryo.writeObject(output, person);
output.close();

// 4. Avro — Apache, schema evolution support
// Good for big data (Kafka, Spark)

// 5. JAXB/XML
JAXBContext ctx = JAXBContext.newInstance(Person.class);
ctx.createMarshaller().marshal(person, System.out); // to XML
Person restored = (Person) ctx.createUnmarshaller().unmarshal(new File("person.xml"));

// 6. MessagePack — compact binary format (like JSON but binary)
// 7. Flatbuffers — zero-copy, Google's format
```

---

### Q65. What is `transient` keyword?

**Answer:**

```java
class User implements Serializable {
    private static final long serialVersionUID = 1L;

    String username;
    String email;

    transient String password;  // NOT serialized — security sensitive
    transient Connection conn;  // NOT serialized — not serializable
    transient int computedValue; // NOT serialized — can be recomputed

    // transient fields have default value after deserialization:
    // null for objects, 0 for int, false for boolean, etc.

    // To restore transient fields after deserialization:
    private void readObject(ObjectInputStream ois)
            throws IOException, ClassNotFoundException {
        ois.defaultReadObject(); // restore non-transient fields
        computedValue = expensiveCompute(); // recompute
        conn = openConnection(); // reconnect
    }
}

// static fields are also NOT serialized (they belong to class, not instance)
```

---

### Q66. How do you handle I/O performance?

**Answer:**

```java
// 1. Use buffering — always wrap unbuffered streams
// BAD: FileInputStream directly (1 system call per byte)
InputStream is = new FileInputStream("file.txt");

// GOOD: BufferedInputStream (reads 8192 bytes per system call)
InputStream is = new BufferedInputStream(new FileInputStream("file.txt"), 65536);

// 2. Reuse buffers — don't create new buffers in loops
byte[] buffer = new byte[8192]; // create once
while (true) {
    int n = is.read(buffer); // reuse
    if (n == -1) break;
    os.write(buffer, 0, n);
}

// 3. Use NIO for large files
try (FileChannel in = FileChannel.open(srcPath, READ);
     FileChannel out = FileChannel.open(dstPath, WRITE, CREATE)) {
    in.transferTo(0, in.size(), out); // OS-optimized copy
}

// 4. Memory-mapped files for random access
MappedByteBuffer mmap = fileChannel.map(READ_WRITE, 0, size);

// 5. Direct buffers for repeated I/O operations
ByteBuffer direct = ByteBuffer.allocateDirect(64 * 1024);

// 6. Batch writes — write in chunks, not byte-by-byte
```

---

### Q67. What is `java.util.zip` for compression?

**Answer:**

```java
import java.util.zip.*;

// Create ZIP archive
try (ZipOutputStream zos = new ZipOutputStream(
        new FileOutputStream("archive.zip"))) {
    zos.setLevel(Deflater.BEST_COMPRESSION); // compression level

    // Add files
    for (Path file : filesToZip) {
        ZipEntry entry = new ZipEntry(file.getFileName().toString());
        zos.putNextEntry(entry);
        Files.copy(file, zos);
        zos.closeEntry();
    }
}

// Extract ZIP archive
try (ZipInputStream zis = new ZipInputStream(
        new FileInputStream("archive.zip"))) {
    ZipEntry entry;
    while ((entry = zis.getNextEntry()) != null) {
        Path outputPath = Path.of("extracted", entry.getName());
        Files.createDirectories(outputPath.getParent());
        Files.copy(zis, outputPath, StandardCopyOption.REPLACE_EXISTING);
        zis.closeEntry();
    }
}

// Deflate without ZIP container
Deflater deflater = new Deflater();
deflater.setInput(data);
deflater.finish();
byte[] compressed = new byte[1024];
int length = deflater.deflate(compressed);
```

---

### Q68. What is the `java.io.Console` vs `System.in/out`?

**Answer:**

```java
// System.in/out — always available
Scanner sc = new Scanner(System.in);
String input = sc.nextLine();
System.out.println("Output");

// Console — only available in real terminal
// null when run in IDE, piped input, background process
Console console = System.console();
if (console != null) {
    // Password masking (no echo to terminal)
    char[] pwd = console.readPassword("Password: ");
    String password = new String(pwd);
    Arrays.fill(pwd, '\0'); // clear from memory

    // Read line
    String name = console.readLine("Name: ");

    // printf
    console.printf("Hello, %s!%n", name);
    console.flush(); // might be needed
}

// Difference:
// Console: interactive terminal, supports password masking
// System.in/out: works in all contexts (piped I/O, tests, etc.)
```

---

### Q69. How do you read properties files?

**Answer:**

```java
// Read Java properties file (key=value format)
Properties props = new Properties();

// From file
try (InputStream is = new FileInputStream("config.properties")) {
    props.load(is);
}

// From classpath resource
try (InputStream is = MyClass.class.getResourceAsStream("/config.properties")) {
    props.load(is);
}

// Get values
String host = props.getProperty("db.host", "localhost"); // with default
int port = Integer.parseInt(props.getProperty("db.port", "5432"));

// Write properties
Properties output = new Properties();
output.setProperty("key", "value");
try (OutputStream os = new FileOutputStream("config.properties")) {
    output.store(os, "Configuration file");
}

// XML properties
try (InputStream is = new FileInputStream("config.xml")) {
    props.loadFromXML(is);
}
try (OutputStream os = new FileOutputStream("config.xml")) {
    props.storeToXML(os, "Config");
}

// Modern alternative: use Jackson or Typesafe Config for complex configs
```

---

### Q70. What is `java.io.File` legacy API?

**Answer:**

```java
// java.io.File — legacy, still used in many APIs
File file = new File("/home/user/document.txt");

// Properties
file.exists();          // does it exist?
file.isFile();          // is a regular file?
file.isDirectory();     // is a directory?
file.canRead();         // readable?
file.canWrite();        // writable?
file.length();          // size in bytes
file.getName();         // "document.txt"
file.getParent();       // "/home/user"
file.getAbsolutePath(); // "/home/user/document.txt"
file.toPath();          // convert to Path

// Operations
file.createNewFile();   // create new file
file.mkdir();           // create directory
file.mkdirs();          // create directories and parents
file.delete();          // delete (doesn't throw exceptions)
file.renameTo(dest);    // move/rename

// Directory listing
File[] files = file.listFiles();                    // all entries
File[] javaFiles = file.listFiles(f -> f.getName().endsWith(".java")); // filtered

// Convert to/from Path (for new code)
Path path = file.toPath();
File legacy = path.toFile();
```

---

## SECTION 6: I/O Best Practices & Patterns (Q71–Q100)

---

### Q71. What are the best practices for file I/O?

**Answer:**

```java
// 1. Always use try-with-resources
try (InputStream is = new FileInputStream("file.txt")) { } // ✓

// 2. Always specify charset
Files.readString(path, StandardCharsets.UTF_8); // ✓
Files.readString(path); // relies on default charset ✗

// 3. Buffer your I/O
new BufferedReader(new FileReader("file.txt")); // ✓
new FileReader("file.txt"); // unbuffered ✗

// 4. Use NIO.2 Files class for file operations
Files.readAllBytes(path);        // ✓ (NIO.2)
new FileInputStream("f").read(); // old way

// 5. Atomic file writes (write to temp, then move)
Path temp = Files.createTempFile("data", ".tmp");
Files.writeString(temp, content);
Files.move(temp, target, StandardCopyOption.ATOMIC_MOVE); // ✓

// 6. Handle large files with streams, not loading all at once
try (Stream<String> lines = Files.lines(path)) {
    lines.forEach(processor::process); // ✓ (lazy)
}
List<String> allLines = Files.readAllLines(path); // loads ALL ✗ for huge files

// 7. Use transferTo/transferFrom for copying
source.transferTo(dest); // ✓ (OS-optimized)
```

---

### Q72. How do you implement a file reader that handles large files?

**Answer:**

```java
// Stream line by line — constant memory usage
void processLargeFile(Path path) throws IOException {
    try (Stream<String> lines = Files.lines(path, StandardCharsets.UTF_8)) {
        lines.parallel()  // optional: parallel processing
             .filter(line -> !line.isBlank())
             .map(String::trim)
             .forEach(this::processLine);
    }
}

// Manual buffered reading
void processLargeFileManual(Path path) throws IOException {
    try (BufferedReader br = Files.newBufferedReader(path, StandardCharsets.UTF_8)) {
        String line;
        while ((line = br.readLine()) != null) {
            processLine(line);
        }
    }
}

// NIO channel approach (most efficient for binary)
void processLargeFileBinary(Path path) throws IOException {
    try (FileChannel fc = FileChannel.open(path, StandardOpenOption.READ)) {
        ByteBuffer buffer = ByteBuffer.allocateDirect(64 * 1024); // 64KB chunks
        while (fc.read(buffer) != -1) {
            buffer.flip();
            processBinaryChunk(buffer);
            buffer.clear();
        }
    }
}
```

---

### Q73. How do you implement file watching?

**Answer:**

```java
class FileWatcher implements Runnable {
    private final Path directory;
    private final WatchService watcher;

    FileWatcher(Path dir) throws IOException {
        this.directory = dir;
        this.watcher = FileSystems.getDefault().newWatchService();
        dir.register(watcher,
            ENTRY_CREATE, ENTRY_DELETE, ENTRY_MODIFY);
    }

    @Override
    public void run() {
        while (true) {
            WatchKey key;
            try {
                key = watcher.take(); // blocks
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return;
            }

            for (WatchEvent<?> event : key.pollEvents()) {
                if (event.kind() == OVERFLOW) continue;
                @SuppressWarnings("unchecked")
                WatchEvent<Path> ev = (WatchEvent<Path>) event;
                Path changed = directory.resolve(ev.context());
                handleChange(ev.kind(), changed);
            }

            if (!key.reset()) break; // directory deleted
        }
    }

    void handleChange(WatchEvent.Kind<?> kind, Path file) {
        System.out.println(kind.name() + ": " + file);
    }
}
```

---

### Q74. How do you implement a simple file cache?

**Answer:**

```java
class FileCache {
    private final Map<Path, byte[]> cache;
    private final int maxSize;

    FileCache(int maxSize) {
        this.maxSize = maxSize;
        // LRU cache using LinkedHashMap
        this.cache = Collections.synchronizedMap(
            new LinkedHashMap<>(16, 0.75f, true) {
                @Override
                protected boolean removeEldestEntry(Map.Entry<Path, byte[]> eldest) {
                    return size() > maxSize;
                }
            }
        );
    }

    byte[] get(Path path) throws IOException {
        return cache.computeIfAbsent(path, p -> {
            try {
                return Files.readAllBytes(p);
            } catch (IOException e) {
                throw new UncheckedIOException(e);
            }
        });
    }

    void invalidate(Path path) {
        cache.remove(path);
    }
}
```

---

### Q75. How do you handle encoding detection?

**Answer:**

```java
// Java doesn't have built-in charset detection
// Use Apache Tika or ICU4J

// Option 1: Apache Tika
// AutoDetectReader reader = new AutoDetectReader(inputStream);
// Charset detectedCharset = reader.getCharset();

// Option 2: BOM (Byte Order Mark) detection
byte[] bom = readBOM(filePath);
Charset charset;
if (bom[0] == (byte)0xEF && bom[1] == (byte)0xBB && bom[2] == (byte)0xBF) {
    charset = StandardCharsets.UTF_8; // UTF-8 BOM
} else if (bom[0] == (byte)0xFF && bom[1] == (byte)0xFE) {
    charset = StandardCharsets.UTF_16LE; // UTF-16 LE BOM
} else if (bom[0] == (byte)0xFE && bom[1] == (byte)0xFF) {
    charset = StandardCharsets.UTF_16BE; // UTF-16 BE BOM
} else {
    charset = StandardCharsets.UTF_8; // assume UTF-8 as default
}

// Option 3: CharsetDecoder with CodingErrorAction.REPORT
CharsetDecoder decoder = StandardCharsets.UTF_8.newDecoder()
    .onMalformedInput(CodingErrorAction.REPORT);
try {
    decoder.decode(ByteBuffer.wrap(Files.readAllBytes(path)));
    // UTF-8 if no exception
} catch (CharacterCodingException e) {
    // Not valid UTF-8
}
```

---

### Q76. What is `java.io.PushbackInputStream`?

**Answer:**

Allows "pushing back" bytes into the stream so they can be re-read.

```java
// PushbackInputStream — look ahead then put back
try (PushbackInputStream pis = new PushbackInputStream(
        new FileInputStream("data.txt"), 8)) { // 8-byte pushback buffer

    // Peek at first bytes (for format detection)
    byte[] header = new byte[4];
    int read = pis.read(header);

    // Determine format from magic bytes
    boolean isPNG = header[0] == (byte)0x89 && header[1] == (byte)'P'
                    && header[2] == (byte)'N' && header[3] == (byte)'G';

    // Push back so the full file can be read again
    pis.unread(header, 0, read);

    // Now read normally from beginning
    if (isPNG) processPNG(pis);
    else processUnknown(pis);
}

// PushbackReader for character streams
PushbackReader pr = new PushbackReader(new FileReader("text.txt"));
int ch = pr.read();
if (ch != '#') pr.unread(ch); // put back if not a comment
```

---

### Q77. How do you work with classpath resources?

**Answer:**

```java
// Read resource from classpath (packaged in JAR)
// Method 1: Class.getResourceAsStream
InputStream is = MyClass.class.getResourceAsStream("/config/settings.properties");
// Note: leading / means from root of classpath

// Method 2: ClassLoader
InputStream is2 = MyClass.class.getClassLoader()
    .getResourceAsStream("config/settings.properties"); // no leading /

// Method 3: URL
URL url = MyClass.class.getResource("/templates/email.html");
String content = new String(url.openStream().readAllBytes(), StandardCharsets.UTF_8);

// Java 11+: Module resources
InputStream is3 = getClass().getModule()
    .getResourceAsStream("com/example/config.properties");

// Read to String
try (InputStream is = MyClass.class.getResourceAsStream("/data.json")) {
    String json = new String(is.readAllBytes(), StandardCharsets.UTF_8);
}

// Read properties from classpath
Properties props = new Properties();
props.load(MyClass.class.getResourceAsStream("/application.properties"));
```

---

### Q78. What is `Files.isSameFile()`?

**Answer:**

```java
// Check if two paths refer to the same file (handles symlinks)
boolean same = Files.isSameFile(
    Path.of("/home/user/file.txt"),
    Path.of("/home/user/link.txt")  // symlink to file.txt
);
// true — both refer to same file

// vs. Path.equals() — just string comparison
Path.of("/home/user/file.txt").equals(Path.of("/home/user/link.txt")); // false

// isSameFile throws IOException if files don't exist
// Path.equals() works even for non-existent paths

// Use case: prevent copying file over itself
if (!Files.isSameFile(source, destination)) {
    Files.copy(source, destination);
} else {
    System.out.println("Source and destination are the same file");
}
```

---

### Q79. How do you tail a log file (monitor new content)?

**Answer:**

```java
class FileTailer implements Runnable {
    private final Path file;
    private volatile boolean running = true;

    FileTailer(Path file) { this.file = file; }

    @Override
    public void run() {
        try (RandomAccessFile raf = new RandomAccessFile(file.toFile(), "r")) {
            raf.seek(raf.length()); // start at end of file

            while (running) {
                String line;
                while ((line = raf.readLine()) != null) {
                    System.out.println(line); // new line
                }
                Thread.sleep(100); // check every 100ms
            }
        } catch (IOException | InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    void stop() { running = false; }
}

// Usage
FileTailer tailer = new FileTailer(Path.of("server.log"));
Thread t = new Thread(tailer, "file-tailer");
t.setDaemon(true);
t.start();
```

---

### Q80. What is `Files.getAttribute()` and `Files.setAttribute()`?

**Answer:**

```java
// Get any file attribute
long size = (Long) Files.getAttribute(path, "basic:size");
FileTime lastModified = (FileTime) Files.getAttribute(path, "basic:lastModifiedTime");

// Set attribute
Files.setAttribute(path, "basic:lastModifiedTime",
    FileTime.from(Instant.now()));

// POSIX permissions
Set<PosixFilePermission> perms = (Set<PosixFilePermission>)
    Files.getAttribute(path, "posix:permissions");

Files.setAttribute(path, "posix:permissions",
    PosixFilePermissions.fromString("rw-r--r--"));

// DOS attributes (Windows)
Boolean hidden = (Boolean) Files.getAttribute(path, "dos:hidden");
Files.setAttribute(path, "dos:hidden", true);

// User-defined attributes
// Must support UserDefinedFileAttributeView
Files.setAttribute(path, "user:my.tag", "value".getBytes(StandardCharsets.UTF_8));
```

---

### Q81. How do you convert between File and URL?

**Answer:**

```java
// File to URL
File file = new File("/home/user/document.txt");
URL url = file.toURI().toURL();      // file:///home/user/document.txt
URI uri = file.toURI();              // file:///home/user/document.txt

// URL to File
URL fileUrl = new URL("file:///home/user/document.txt");
File fromUrl = new File(fileUrl.toURI());

// Path to URL
Path path = Path.of("/home/user/document.txt");
URL pathUrl = path.toUri().toURL();

// Reading from URL
try (InputStream is = new URL("https://api.example.com/data").openStream()) {
    String content = new String(is.readAllBytes(), StandardCharsets.UTF_8);
}

// With URLConnection for more control
HttpURLConnection conn = (HttpURLConnection) new URL("https://example.com").openConnection();
conn.setRequestMethod("GET");
conn.setConnectTimeout(5000);
conn.setReadTimeout(10000);
try (InputStream is = conn.getInputStream()) {
    String response = new String(is.readAllBytes());
}
```

---

### Q82. What is `Checksum` and `CRC32`?

**Answer:**

```java
import java.util.zip.*;

// CRC32 checksum
CRC32 crc = new CRC32();
crc.update("Hello World".getBytes());
long checksum = crc.getValue(); // 222957957

// Verify file integrity
CRC32 crc = new CRC32();
try (InputStream is = new CheckedInputStream(
        new FileInputStream("data.bin"), crc)) {
    is.transferTo(OutputStream.nullOutputStream()); // read all
}
long fileChecksum = crc.getValue();

// Adler32 (faster, less reliable than CRC32)
Adler32 adler = new Adler32();
adler.update("Hello".getBytes());
adler.getValue();

// CheckedOutputStream
try (CheckedOutputStream cos = new CheckedOutputStream(
        new FileOutputStream("output.bin"), new CRC32())) {
    cos.write(data);
    long writtenChecksum = cos.getChecksum().getValue();
}
```

---

### Q83. How do you handle I/O errors gracefully?

**Answer:**

```java
// Common I/O exceptions
try (FileInputStream fis = new FileInputStream("file.txt")) {
    fis.read();
} catch (FileNotFoundException e) {
    System.err.println("File not found: " + e.getMessage());
    // Prompt user to select different file
} catch (SecurityException e) {
    System.err.println("Permission denied: " + e.getMessage());
    // Request appropriate permissions
} catch (IOException e) {
    System.err.println("I/O error: " + e.getMessage());
    // Log and retry or fail gracefully
}

// Using Optional for safe file reading
Optional<String> readFileSafely(Path path) {
    try {
        return Optional.of(Files.readString(path));
    } catch (IOException e) {
        log.warn("Cannot read file: " + path, e);
        return Optional.empty();
    }
}

// Retry logic for transient errors
void writeWithRetry(Path path, String content, int maxRetries) {
    for (int attempt = 1; attempt <= maxRetries; attempt++) {
        try {
            Files.writeString(path, content);
            return; // success
        } catch (IOException e) {
            if (attempt == maxRetries) throw new UncheckedIOException(e);
            try { Thread.sleep(1000 * attempt); } catch (InterruptedException ie) {
                Thread.currentThread().interrupt();
                throw new RuntimeException(ie);
            }
        }
    }
}
```

---

### Q84. What is `java.io.Closeable` vs `java.lang.AutoCloseable`?

**Answer:**

```java
// AutoCloseable — Java 7+, base interface for try-with-resources
public interface AutoCloseable {
    void close() throws Exception; // can throw any Exception
}

// Closeable — extends AutoCloseable, narrower
public interface Closeable extends AutoCloseable {
    void close() throws IOException; // throws only IOException
}

// All java.io streams implement Closeable
InputStream implements Closeable
OutputStream implements Closeable
Reader implements Closeable
Writer implements Closeable

// Custom AutoCloseable
class DatabaseConnection implements AutoCloseable {
    @Override
    public void close() throws Exception { // or IOException
        disconnect();
        System.out.println("Connection closed");
    }
}

// Both work in try-with-resources
try (DatabaseConnection db = new DatabaseConnection()) { }

// Idempotent close — closing multiple times should be safe
class SafeResource implements AutoCloseable {
    private boolean closed = false;
    public void close() {
        if (!closed) {
            cleanup();
            closed = true;
        }
    }
}
```

---

### Q85. How do you work with ZIP file system?

**Answer:**

```java
// Create ZIP file
Map<String, String> env = Map.of("create", "true");
URI zipUri = URI.create("jar:" + Path.of("new.zip").toUri());

try (FileSystem zipFs = FileSystems.newFileSystem(zipUri, env)) {
    // Add files to ZIP
    Path inside = zipFs.getPath("/config.txt");
    Files.writeString(inside, "key=value");

    Path inside2 = zipFs.getPath("/data/file.csv");
    Files.createDirectories(inside2.getParent());
    Files.copy(Path.of("localfile.csv"), inside2);
}

// Read from existing ZIP
try (FileSystem zipFs = FileSystems.newFileSystem(Path.of("archive.zip"))) {
    // List all files
    try (Stream<Path> stream = Files.walk(zipFs.getPath("/"))) {
        stream.filter(Files::isRegularFile)
              .forEach(System.out::println);
    }

    // Read specific file
    String content = Files.readString(zipFs.getPath("/config.txt"));
}

// Modify existing ZIP (open without "create" to modify)
try (FileSystem zipFs = FileSystems.newFileSystem(Path.of("archive.zip"))) {
    Files.delete(zipFs.getPath("/old.txt"));         // delete
    Files.writeString(zipFs.getPath("/new.txt"), "..."); // add
}
```

---

### Q86. How do you implement pipe pattern with Java I/O?

**Answer:**

```java
// Transform streams pipeline
void processFile(Path input, Path output) throws IOException {
    try (InputStream raw = new BufferedInputStream(new FileInputStream(input.toFile()));
         InputStream gzipped = new GZIPInputStream(raw);
         InputStream counted = new CountingInputStream(gzipped); // Apache Commons IO
         Reader reader = new InputStreamReader(counted, StandardCharsets.UTF_8);
         BufferedReader buffered = new BufferedReader(reader);
         BufferedWriter writer = Files.newBufferedWriter(output)) {

        buffered.lines()
                .map(String::toUpperCase)
                .filter(l -> !l.isBlank())
                .forEach(line -> {
                    try {
                        writer.write(line);
                        writer.newLine();
                    } catch (IOException e) {
                        throw new UncheckedIOException(e);
                    }
                });
    }
}
```

---

### Q87. What are Java NIO Selectors and how do you use them for a server?

**Answer:**

```java
// Non-blocking echo server using Selector
public class EchoServer {
    void start(int port) throws IOException {
        Selector selector = Selector.open();

        ServerSocketChannel server = ServerSocketChannel.open();
        server.configureBlocking(false);
        server.bind(new InetSocketAddress(port));
        server.register(selector, SelectionKey.OP_ACCEPT);

        while (true) {
            selector.select(); // block until events
            Iterator<SelectionKey> keys = selector.selectedKeys().iterator();

            while (keys.hasNext()) {
                SelectionKey key = keys.next();
                keys.remove();

                if (key.isAcceptable()) {
                    ServerSocketChannel sc = (ServerSocketChannel) key.channel();
                    SocketChannel client = sc.accept();
                    client.configureBlocking(false);
                    client.register(selector, SelectionKey.OP_READ,
                        ByteBuffer.allocate(1024)); // attach buffer
                } else if (key.isReadable()) {
                    SocketChannel client = (SocketChannel) key.channel();
                    ByteBuffer buf = (ByteBuffer) key.attachment();
                    int read = client.read(buf);
                    if (read == -1) { client.close(); continue; }
                    buf.flip();
                    client.write(buf); // echo back
                    buf.clear();
                }
            }
        }
    }
}
```

---

### Q88. What is `Files.newInputStream()` vs `new FileInputStream()`?

**Answer:**

```java
// Files.newInputStream — NIO-based, uses Path
try (InputStream is = Files.newInputStream(
        Path.of("file.txt"),
        StandardOpenOption.READ)) {
    byte[] data = is.readAllBytes();
}

// FileInputStream — classic java.io
try (InputStream is = new FileInputStream("file.txt")) {
    byte[] data = is.readAllBytes();
}

// Files.newInputStream advantages:
// - Works with Path (NIO)
// - Supports OpenOptions
// - Consistent with NIO.2 API
// - No need to convert path to string

// FileInputStream advantages:
// - Works with File (for legacy APIs)
// - Slightly simpler for basic use

// Files.newInputStream uses a FileChannel internally
// Slightly different behavior for special files (e.g., /dev/stdin)

// Recommendation: prefer Files.newInputStream for new code
```

---

### Q89. How do you copy directory recursively?

**Answer:**

```java
// Method 1: Files.walk
void copyDirectory(Path source, Path destination) throws IOException {
    Files.walk(source)
         .forEach(sourcePath -> {
             try {
                 Path targetPath = destination.resolve(
                     source.relativize(sourcePath));
                 if (Files.isDirectory(sourcePath)) {
                     Files.createDirectories(targetPath);
                 } else {
                     Files.copy(sourcePath, targetPath,
                         StandardCopyOption.REPLACE_EXISTING);
                 }
             } catch (IOException e) {
                 throw new UncheckedIOException(e);
             }
         });
}

// Method 2: FileVisitor
Files.walkFileTree(source, new SimpleFileVisitor<Path>() {
    @Override
    public FileVisitResult preVisitDirectory(Path dir, BasicFileAttributes attrs)
            throws IOException {
        Files.createDirectories(destination.resolve(source.relativize(dir)));
        return FileVisitResult.CONTINUE;
    }

    @Override
    public FileVisitResult visitFile(Path file, BasicFileAttributes attrs)
            throws IOException {
        Files.copy(file, destination.resolve(source.relativize(file)),
            StandardCopyOption.REPLACE_EXISTING);
        return FileVisitResult.CONTINUE;
    }
});
```

---

### Q90. What is `java.io.InputStream.transferTo()`? (Java 9+)

**Answer:**

```java
// InputStream.transferTo(OutputStream) — Java 9+
// Reads all bytes from this stream and writes to the given stream
// Returns number of bytes transferred

// Copy file
try (InputStream is = new FileInputStream("source.txt");
     OutputStream os = new FileOutputStream("dest.txt")) {
    long bytes = is.transferTo(os); // cleaner than manual buffer loop
}

// Write to response
try (InputStream resource = MyClass.class.getResourceAsStream("/template.html");
     OutputStream response = httpResponse.getOutputStream()) {
    resource.transferTo(response);
}

// In-memory processing
ByteArrayOutputStream baos = new ByteArrayOutputStream();
try (InputStream is = conn.getInputStream()) {
    is.transferTo(baos);
}
byte[] responseBytes = baos.toByteArray();

// Equivalent but more verbose before Java 9:
byte[] buffer = new byte[8192];
int n;
while ((n = is.read(buffer)) != -1) {
    os.write(buffer, 0, n);
}
```

---

### Q91-Q100 — Quick Reference

**Q91: What is `Files.readAllLines()` limit?**
```java
// readAllLines loads ENTIRE file into memory → avoid for large files
// Use Files.lines() stream instead for large files
List<String> lines = Files.readAllLines(path); // all in memory!
try (Stream<String> lines = Files.lines(path)) { // lazy! } // better
```

**Q92: What is `java.io.Externalizable` vs `Serializable`?**
```
Serializable: automatic, uses reflection, slower
Externalizable: manual, full control, faster, requires no-arg constructor
```

**Q93: What is `ObjectOutputStream.writeReplace()`?**
```java
protected Object writeReplace() throws ObjectStreamException {
    return new SerializationProxy(this); // write proxy instead of this
}
```

**Q94: What is `Files.createTempFile()` vs `File.createTempFile()`?**
```java
Path temp = Files.createTempFile("prefix", ".suffix");  // NIO.2
File temp2 = File.createTempFile("prefix", ".suffix"); // legacy
// Both create temp files in default temp dir
// Files.createTempFile more configurable with attributes/dir
```

**Q95: What is `StdIn.readLine()` in competitive programming?**
```java
// Fastest input reading in competitive programming
BufferedReader br = new BufferedReader(new InputStreamReader(System.in));
StringTokenizer st = new StringTokenizer(br.readLine());
int n = Integer.parseInt(st.nextToken());
int m = Integer.parseInt(st.nextToken());
```

**Q96: What is `java.nio.file.Files.isSameFile()` use case?**
```java
// Check if source != destination before copy (prevent overwrite)
if (!Files.isSameFile(src, dst)) Files.copy(src, dst);
```

**Q97: What is `FileChannel.lock()` for?**
```java
// Prevent multiple processes from writing same file simultaneously
// File lock — visible to all JVM processes on same machine
try (FileLock lock = channel.lock()) { updateSharedFile(); }
```

**Q98: What is `InputStream.available()`?**
```java
// Returns estimated bytes available without blocking
// NOT reliable for blocking I/O — use only as hint
int available = is.available();
```

**Q99: What is `OutputStreamWriter` vs `FileWriter`?**
```java
// FileWriter — uses default charset (avoid!)
new FileWriter("file.txt"); // default charset

// OutputStreamWriter — specify charset (preferred)
new OutputStreamWriter(new FileOutputStream("file.txt"), StandardCharsets.UTF_8);
```

**Q100: What are the top Java I/O best practices?**

1. **Always close resources** — use try-with-resources.
2. **Always specify charset** — `StandardCharsets.UTF_8`.
3. **Buffer your I/O** — always wrap with Buffered streams.
4. **Use NIO.2 Files** class for file operations.
5. **Use NIO Channels+Selectors** for high-performance network I/O.
6. **Use `Files.lines()`** (lazy stream) for large files.
7. **Use `transferTo()`** for stream copying (Java 9+).
8. **Atomic file writes** — write temp, then move.
9. **Specify buffer sizes** appropriate to workload.
10. **Avoid Java serialization** — use JSON/Protobuf/Kryo.

---

*Good luck with your Java I/O & NIO interviews! 🚀*
