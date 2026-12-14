// Runs Stockfish inside the app for MAS chess.
//
// PC MAS starts Stockfish as a separate program and talks to it through its
// stdin/stdout. iOS doesn't allow starting programs, so Stockfish is compiled
// into the app instead, and this file gives MAS the same thing: a pair of
// pipes with a UCI engine on the other end.
//
// The engine only exists while a game is being played. mas_sf_open() starts
// it on its own thread; when the game closes its end of the input pipe, the
// engine quits, its search threads are joined and its hash table is freed.
// Nothing is left running or allocated between games.

#include <cerrno>
#include <condition_variable>
#include <csignal>
#include <iostream>
#include <mutex>
#include <streambuf>
#include <thread>
#include <chrono>

#include <fcntl.h>
#include <pthread.h>
#include <unistd.h>

#include "bitboard.h"
#include "evaluate.h"
#include "position.h"
#include "search.h"
#include "thread.h"
#include "tt.h"
#include "uci.h"
#include "syzygy/tbprobe.h"

namespace PSQT {
  void init();
}

namespace {

// std::streambuf that reads from a file descriptor.
class FdInBuf : public std::streambuf {
public:
  explicit FdInBuf(int fd) : fd(fd) { setg(buf, buf, buf); }
protected:
  int_type underflow() override {
    if (gptr() < egptr())
        return traits_type::to_int_type(*gptr());
    ssize_t n;
    do n = ::read(fd, buf, sizeof(buf)); while (n < 0 && errno == EINTR);
    if (n <= 0)
        return traits_type::eof();
    setg(buf, buf, buf + n);
    return traits_type::to_int_type(*gptr());
  }
private:
  int fd;
  char buf[1024];
};

// std::streambuf that writes to a file descriptor. Output is sent on every
// flush (Stockfish flushes after each line). If the game has stopped
// listening, output is dropped.
class FdOutBuf : public std::streambuf {
public:
  explicit FdOutBuf(int fd) : fd(fd) { setp(buf, buf + sizeof(buf)); }
  ~FdOutBuf() override { flush(); }
protected:
  int_type overflow(int_type c) override {
    if (!flush())
        return traits_type::eof();
    if (!traits_type::eq_int_type(c, traits_type::eof()))
    {
        *pptr() = traits_type::to_char_type(c);
        pbump(1);
    }
    return traits_type::not_eof(c);
  }
  int sync() override { return flush() ? 0 : -1; }
private:
  bool flush() {
    const char* p = pbase();
    while (p < pptr())
    {
        ssize_t n = ::write(fd, p, pptr() - p);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            break; // reader gone: drop the rest
        p += n;
    }
    setp(buf, buf + sizeof(buf));
    return true;
  }
  int fd;
  char buf[1024];
};

std::mutex lock;
std::condition_variable idle;
bool running = false;   // an engine session is active
bool tables_ready = false;

struct Session { int in_fd; int out_fd; };

void* run_session(void* arg) {

  Session s = *static_cast<Session*>(arg);
  delete static_cast<Session*>(arg);

  // Lookup tables that never change; built on the first game only.
  if (!tables_ready)
  {
      UCI::init(Options);
      PSQT::init();
      Bitboards::init();
      Position::init();
      Bitbases::init();
      Search::init();
      Pawns::init();
      Tablebases::init(Options["SyzygyPath"]);
      tables_ready = true;
  }

  {
      FdInBuf  in(s.in_fd);
      FdOutBuf out(s.out_fd);
      std::streambuf* old_in  = std::cin.rdbuf(&in);
      std::streambuf* old_out = std::cout.rdbuf(&out);
      std::cin.clear();

      // Per-game resources.
      Threads.init();
      TT.resize(Options["Hash"]);

      char name[] = "stockfish";
      char* argv[] = { name, nullptr };
      UCI::loop(1, argv);   // returns when the game closes the input pipe

      // Free them again.
      Threads.exit();
      TT.release();

      std::cout.flush();
      std::cin.rdbuf(old_in);
      std::cout.rdbuf(old_out);
  }

  ::close(s.in_fd);
  ::close(s.out_fd);   // the game's reader sees end-of-file

  {
      std::lock_guard<std::mutex> g(lock);
      running = false;
  }
  idle.notify_all();
  return nullptr;
}

} // namespace


// Starts a Stockfish session. On success returns 0 and gives the game the
// write end of the engine's input and the read end of its output. Returns
// -1 if a previous session is still shutting down after a few seconds, or
// if the pipes or thread can't be created.
extern "C" __attribute__((visibility("default"), used))
int mas_sf_open(int* to_engine, int* from_engine) {

  std::unique_lock<std::mutex> g(lock);
  if (!idle.wait_for(g, std::chrono::seconds(5), []{ return !running; }))
      return -1;

  int in[2], out[2];
  if (::pipe(in) != 0)
      return -1;
  if (::pipe(out) != 0)
  {
      ::close(in[0]); ::close(in[1]);
      return -1;
  }
  for (int fd : { in[0], in[1], out[0], out[1] })
      ::fcntl(fd, F_SETFD, FD_CLOEXEC);
#ifdef F_SETNOSIGPIPE
  // Writing to a pipe nobody reads must not kill the app.
  ::fcntl(out[1], F_SETNOSIGPIPE, 1);
  ::fcntl(in[1], F_SETNOSIGPIPE, 1);
#endif

  // Search recursion needs more stack than a default secondary thread has.
  pthread_attr_t attr;
  pthread_attr_init(&attr);
  pthread_attr_setstacksize(&attr, 8 * 1024 * 1024);
  pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);

  pthread_t th;
  Session* s = new Session{ in[0], out[1] };
  if (pthread_create(&th, &attr, run_session, s) != 0)
  {
      pthread_attr_destroy(&attr);
      delete s;
      ::close(in[0]); ::close(in[1]); ::close(out[0]); ::close(out[1]);
      return -1;
  }
  pthread_attr_destroy(&attr);

  running = true;
  *to_engine = in[1];
  *from_engine = out[0];
  return 0;
}

// 1 while an engine session is running (for tests).
extern "C" __attribute__((visibility("default"), used))
int mas_sf_running() {
  std::lock_guard<std::mutex> g(lock);
  return running ? 1 : 0;
}
