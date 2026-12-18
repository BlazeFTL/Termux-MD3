/*
 * md3pathfix: LD_PRELOAD shim that maps the official Termux prefix (/data/data/com.termux)
 * to this app's data directory (MD3_DATA_DIR), so the official bootstrap and package repo
 * work under a custom application id.
 *
 * It rewrites path arguments of libc file/exec calls, symlink targets, #! interpreters
 * and environment values (including LD_PRELOAD, which is kept pointing at this library).
 * Shared-library lookup is handled outside: the app sets LD_LIBRARY_PATH.
 */
#define _GNU_SOURCE
#include <dirent.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#ifdef __GLIBC__
#include <spawn.h>
#endif
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/statvfs.h>
#include <sys/time.h>
#include <sys/types.h>
#include <unistd.h>
#include <utime.h>

#ifndef MD3_OLD_PREFIX
#define MD3_OLD_PREFIX "/data/data/com.termux"
#endif

#define MD3_OLD_LEN (sizeof(MD3_OLD_PREFIX) - 1)
#define MD3_PATH_MAX 4096

extern char **environ;

static char g_new[512];
static size_t g_new_len;
static int g_init;

static void md3_init(void) {
    const char *n = getenv("MD3_DATA_DIR");
    if (n && *n && strlen(n) < sizeof(g_new)) {
        strcpy(g_new, n);
        g_new_len = strlen(n);
    }
    g_init = 1;
}

static int has_old_prefix(const char *s) {
    if (strncmp(s, MD3_OLD_PREFIX, MD3_OLD_LEN) != 0) return 0;
    return s[MD3_OLD_LEN] == '/' || s[MD3_OLD_LEN] == '\0';
}

/* Rewrite a leading old prefix. Returns path itself when nothing to do. */
static const char *fix(const char *path, char *buf, size_t cap) {
    if (!path) return path;
    if (!g_init) md3_init();
    if (!g_new_len) return path;
    if (!has_old_prefix(path)) return path;
    size_t rest = strlen(path + MD3_OLD_LEN);
    if (g_new_len + rest + 1 > cap) return path;
    memcpy(buf, g_new, g_new_len);
    memcpy(buf + g_new_len, path + MD3_OLD_LEN, rest + 1);
    return buf;
}

/* Replace every old-prefix occurrence (on path boundaries) inside s. malloc'd, or NULL if unchanged. */
static char *replace_all(const char *s) {
    if (!s) return NULL;
    if (!g_init) md3_init();
    if (!g_new_len) return NULL;
    const char *p = s;
    size_t hits = 0;
    while ((p = strstr(p, MD3_OLD_PREFIX)) != NULL) {
        char c = p[MD3_OLD_LEN];
        if (c == '/' || c == '\0' || c == ':' || c == ' ' || c == '"' || c == '\'') hits++;
        p += MD3_OLD_LEN;
    }
    if (!hits) return NULL;
    size_t cap = strlen(s) + hits * (g_new_len > MD3_OLD_LEN ? g_new_len - MD3_OLD_LEN : 0) + 1;
    char *out = (char *) malloc(cap);
    if (!out) return NULL;
    char *w = out;
    p = s;
    for (;;) {
        const char *q = strstr(p, MD3_OLD_PREFIX);
        if (!q) {
            strcpy(w, p);
            break;
        }
        char c = q[MD3_OLD_LEN];
        memcpy(w, p, (size_t) (q - p));
        w += q - p;
        if (c == '/' || c == '\0' || c == ':' || c == ' ' || c == '"' || c == '\'') {
            memcpy(w, g_new, g_new_len);
            w += g_new_len;
        } else {
            memcpy(w, MD3_OLD_PREFIX, MD3_OLD_LEN);
            w += MD3_OLD_LEN;
        }
        p = q + MD3_OLD_LEN;
    }
    return out;
}

#define LOOKUP(name) ((void *) dlsym(RTLD_NEXT, name))

/* ---- generic one-path wrapper ------------------------------------------------------------ */
#define WRAP(RET, NAME, PARAMS, CALL, P)                         \
    RET NAME PARAMS {                                            \
        static RET (*real) PARAMS;                               \
        if (!real) real = (RET (*) PARAMS) LOOKUP(#NAME);        \
        char b_[MD3_PATH_MAX];                                   \
        P = fix(P, b_, sizeof(b_));                              \
        return real CALL;                                        \
    }

#define WRAP2(RET, NAME, PARAMS, CALL, P, Q)                     \
    RET NAME PARAMS {                                            \
        static RET (*real) PARAMS;                               \
        if (!real) real = (RET (*) PARAMS) LOOKUP(#NAME);        \
        char b_[MD3_PATH_MAX], c_[MD3_PATH_MAX];                 \
        P = fix(P, b_, sizeof(b_));                              \
        Q = fix(Q, c_, sizeof(c_));                              \
        return real CALL;                                        \
    }

WRAP(int, access, (const char *path, int mode), (path, mode), path)
WRAP(int, faccessat, (int fd, const char *path, int mode, int flags), (fd, path, mode, flags), path)
WRAP(int, stat, (const char *path, struct stat *st), (path, st), path)
WRAP(int, lstat, (const char *path, struct stat *st), (path, st), path)
WRAP(int, fstatat, (int fd, const char *path, struct stat *st, int flags), (fd, path, st, flags), path)
#ifndef stat64
WRAP(int, stat64, (const char *path, struct stat64 *st), (path, st), path)
WRAP(int, lstat64, (const char *path, struct stat64 *st), (path, st), path)
WRAP(int, fstatat64, (int fd, const char *path, struct stat64 *st, int flags), (fd, path, st, flags), path)
#endif
WRAP(int, statfs, (const char *path, struct statfs *st), (path, st), path)
WRAP(int, statvfs, (const char *path, struct statvfs *st), (path, st), path)
WRAP(ssize_t, readlink, (const char *path, char *buf, size_t len), (path, buf, len), path)
WRAP(ssize_t, readlinkat, (int fd, const char *path, char *buf, size_t len), (fd, path, buf, len), path)
WRAP(DIR *, opendir, (const char *path), (path), path)
WRAP(int, chdir, (const char *path), (path), path)
WRAP(int, mkdir, (const char *path, mode_t mode), (path, mode), path)
WRAP(int, mkdirat, (int fd, const char *path, mode_t mode), (fd, path, mode), path)
WRAP(int, rmdir, (const char *path), (path), path)
WRAP(int, unlink, (const char *path), (path), path)
WRAP(int, unlinkat, (int fd, const char *path, int flags), (fd, path, flags), path)
WRAP(int, remove, (const char *path), (path), path)
WRAP(int, chmod, (const char *path, mode_t mode), (path, mode), path)
WRAP(int, fchmodat, (int fd, const char *path, mode_t mode, int flags), (fd, path, mode, flags), path)
WRAP(int, chown, (const char *path, uid_t u, gid_t g), (path, u, g), path)
WRAP(int, lchown, (const char *path, uid_t u, gid_t g), (path, u, g), path)
WRAP(int, fchownat, (int fd, const char *path, uid_t u, gid_t g, int flags), (fd, path, u, g, flags), path)
WRAP(int, truncate, (const char *path, off_t len), (path, len), path)
WRAP(int, utimes, (const char *path, const struct timeval tv[2]), (path, tv), path)
WRAP(int, utime, (const char *path, const struct utimbuf *t), (path, t), path)
WRAP(int, utimensat, (int fd, const char *path, const struct timespec ts[2], int flags), (fd, path, ts, flags), path)
WRAP(int, mkfifo, (const char *path, mode_t mode), (path, mode), path)
WRAP(int, mknod, (const char *path, mode_t mode, dev_t dev), (path, mode, dev), path)
WRAP(char *, realpath, (const char *path, char *resolved), (path, resolved), path)
WRAP(FILE *, fopen, (const char *path, const char *mode), (path, mode), path)
WRAP(FILE *, freopen, (const char *path, const char *mode, FILE *f), (path, mode, f), path)
WRAP(int, creat, (const char *path, mode_t mode), (path, mode), path)
WRAP(int, __open_2, (const char *path, int flags), (path, flags), path)
WRAP(int, __openat_2, (int fd, const char *path, int flags), (fd, path, flags), path)
WRAP(ssize_t, __readlink_chk, (const char *path, char *buf, size_t len, size_t blen), (path, buf, len, blen), path)
WRAP(ssize_t, __readlinkat_chk, (int fd, const char *path, char *buf, size_t len, size_t blen), (fd, path, buf, len, blen), path)
int md3_statx(int fd, const char *path, int flags, unsigned int mask, void *buf) __asm__("statx");
int md3_statx(int fd, const char *path, int flags, unsigned int mask, void *buf) {
    static int (*real)(int, const char *, int, unsigned int, void *);
    if (!real) real = (int (*)(int, const char *, int, unsigned int, void *)) LOOKUP("statx");
    char b_[MD3_PATH_MAX];
    return real(fd, fix(path, b_, sizeof(b_)), flags, mask, buf);
}
WRAP(int, inotify_add_watch, (int fd, const char *path, uint32_t mask), (fd, path, mask), path)
WRAP2(int, rename, (const char *a, const char *b), (a, b), a, b)
WRAP2(int, link, (const char *a, const char *b), (a, b), a, b)
WRAP2(int, symlink, (const char *target, const char *linkpath), (target, linkpath), target, linkpath)

int linkat(int ofd, const char *a, int nfd, const char *b, int flags) {
    static int (*real)(int, const char *, int, const char *, int);
    if (!real) real = (int (*)(int, const char *, int, const char *, int)) LOOKUP("linkat");
    char b_[MD3_PATH_MAX], c_[MD3_PATH_MAX];
    return real(ofd, fix(a, b_, sizeof(b_)), nfd, fix(b, c_, sizeof(c_)), flags);
}

int renameat(int ofd, const char *a, int nfd, const char *b) {
    static int (*real)(int, const char *, int, const char *);
    if (!real) real = (int (*)(int, const char *, int, const char *)) LOOKUP("renameat");
    char b_[MD3_PATH_MAX], c_[MD3_PATH_MAX];
    return real(ofd, fix(a, b_, sizeof(b_)), nfd, fix(b, c_, sizeof(c_)));
}

int symlinkat(const char *target, int fd, const char *linkpath) {
    static int (*real)(const char *, int, const char *);
    if (!real) real = (int (*)(const char *, int, const char *)) LOOKUP("symlinkat");
    char b_[MD3_PATH_MAX], c_[MD3_PATH_MAX];
    return real(fix(target, b_, sizeof(b_)), fd, fix(linkpath, c_, sizeof(c_)));
}

/* ---- open family (variadic mode) --------------------------------------------------------- */
static int wants_mode(int flags) {
    if (flags & O_CREAT) return 1;
#ifdef O_TMPFILE
    if ((flags & O_TMPFILE) == O_TMPFILE) return 1;
#endif
    return 0;
}

#define OPEN_WRAP(NAME)                                                   \
    int NAME(const char *path, int flags, ...) {                          \
        static int (*real)(const char *, int, ...);                       \
        if (!real) real = (int (*)(const char *, int, ...)) LOOKUP(#NAME); \
        mode_t mode = 0;                                                  \
        if (wants_mode(flags)) {                                          \
            va_list ap;                                                   \
            va_start(ap, flags);                                          \
            mode = (mode_t) va_arg(ap, int);                              \
            va_end(ap);                                                   \
        }                                                                 \
        char b_[MD3_PATH_MAX];                                            \
        return real(fix(path, b_, sizeof(b_)), flags, mode);              \
    }

#define OPENAT_WRAP(NAME)                                                         \
    int NAME(int fd, const char *path, int flags, ...) {                          \
        static int (*real)(int, const char *, int, ...);                          \
        if (!real) real = (int (*)(int, const char *, int, ...)) LOOKUP(#NAME);   \
        mode_t mode = 0;                                                          \
        if (wants_mode(flags)) {                                                  \
            va_list ap;                                                           \
            va_start(ap, flags);                                                  \
            mode = (mode_t) va_arg(ap, int);                                      \
            va_end(ap);                                                           \
        }                                                                         \
        char b_[MD3_PATH_MAX];                                                    \
        return real(fd, fix(path, b_, sizeof(b_)), flags, mode);                  \
    }

OPEN_WRAP(open)
OPENAT_WRAP(openat)
#ifndef open64
OPEN_WRAP(open64)
OPENAT_WRAP(openat64)
#endif

/* ---- mkstemp/mkdtemp: copy the generated suffix back into the caller's template ---------- */
static void copy_suffix(char *orig, const char *fixed, size_t suffix_len) {
    size_t on = strlen(orig), fn = strlen(fixed);
    if (on >= suffix_len && fn >= suffix_len) memcpy(orig + on - suffix_len, fixed + fn - suffix_len, suffix_len);
}

int mkstemp(char *tmpl) {
    static int (*real)(char *);
    if (!real) real = (int (*)(char *)) LOOKUP("mkstemp");
    char b_[MD3_PATH_MAX];
    const char *f = fix(tmpl, b_, sizeof(b_));
    if (f == tmpl) return real(tmpl);
    int fd = real(b_);
    if (fd >= 0) copy_suffix(tmpl, b_, 6);
    return fd;
}

char *mkdtemp(char *tmpl) {
    static char *(*real)(char *);
    if (!real) real = (char *(*)(char *)) LOOKUP("mkdtemp");
    char b_[MD3_PATH_MAX];
    const char *f = fix(tmpl, b_, sizeof(b_));
    if (f == tmpl) return real(tmpl);
    char *r = real(b_);
    if (r) {
        copy_suffix(tmpl, b_, 6);
        return tmpl;
    }
    return NULL;
}

/* ---- exec / spawn ------------------------------------------------------------------------ */
static char **fix_env(char *const envp[]) {
    if (!envp) return NULL;
    if (!g_init) md3_init();
    if (!g_new_len) return (char **) envp;
    size_t n = 0;
    while (envp[n]) n++;
    char **out = (char **) calloc(n + 2, sizeof(char *));
    if (!out) return (char **) envp;
    const char *shim = NULL;
    for (size_t i = 0; i < n; i++)
        if (strncmp(envp[i], "MD3_SHIM=", 9) == 0) shim = envp[i] + 9;
    int saw_preload = 0;
    for (size_t i = 0; i < n; i++) {
        char *e = envp[i];
        char *r = NULL;
        if (strncmp(e, "LD_PRELOAD=", 11) == 0) {
            saw_preload = 1;
            char *rep = replace_all(e + 11);
            const char *val = rep ? rep : e + 11;
            if (shim && *shim && !strstr(val, shim)) {
                size_t len = 11 + strlen(shim) + 1 + strlen(val) + 1;
                r = (char *) malloc(len);
                if (r) snprintf(r, len, "LD_PRELOAD=%s%s%s", shim, *val ? ":" : "", val);
            } else if (rep) {
                size_t len = 11 + strlen(rep) + 1;
                r = (char *) malloc(len);
                if (r) snprintf(r, len, "LD_PRELOAD=%s", rep);
            }
            free(rep);
        } else if (strstr(e, MD3_OLD_PREFIX)) {
            char *rep = replace_all(e);
            r = rep;
        }
        out[i] = r ? r : e;
    }
    if (!saw_preload && shim && *shim) {
        size_t len = 11 + strlen(shim) + 1;
        char *r = (char *) malloc(len);
        if (r) {
            snprintf(r, len, "LD_PRELOAD=%s", shim);
            out[n] = r;
        }
    }
    return out;
}

static void free_env(char **fixed, char *const orig[]) {
    if (!fixed || fixed == (char **) orig) return;
    for (size_t i = 0; fixed[i]; i++) {
        int shared = 0;
        for (size_t j = 0; orig && orig[j]; j++)
            if (fixed[i] == orig[j]) {
                shared = 1;
                break;
            }
        if (!shared) free(fixed[i]);
    }
    free(fixed);
}

/*
 * If path is a script whose #! interpreter lives under the old prefix, build the equivalent
 * (interpreter, argv) pair. Returns 1 and fills ninterp and nargv (malloc'd) in that case.
 */
static int shebang_fix(const char *path, char *const argv[], char **ninterp, char ***nargv) {
    static int (*real_open)(const char *, int, ...);
    if (!real_open) real_open = (int (*)(const char *, int, ...)) LOOKUP("open");
    int fd = real_open(path, O_RDONLY);
    if (fd < 0) return 0;
    char line[512];
    ssize_t n = read(fd, line, sizeof(line) - 1);
    close(fd);
    if (n < 4 || line[0] != '#' || line[1] != '!') return 0;
    line[n] = '\0';
    char *nl = strchr(line, '\n');
    if (nl) *nl = '\0';
    char *interp = line + 2;
    while (*interp == ' ' || *interp == '\t') interp++;
    if (!has_old_prefix(interp)) return 0;
    char *arg = interp;
    while (*arg && *arg != ' ' && *arg != '\t') arg++;
    char *opt = NULL;
    if (*arg) {
        *arg++ = '\0';
        while (*arg == ' ' || *arg == '\t') arg++;
        if (*arg) {
            opt = arg;
            size_t l = strlen(opt);
            while (l > 0 && (opt[l - 1] == ' ' || opt[l - 1] == '\t' || opt[l - 1] == '\r')) opt[--l] = '\0';
            if (!*opt) opt = NULL;
        }
    }
    char b_[MD3_PATH_MAX];
    const char *fi = fix(interp, b_, sizeof(b_));
    size_t argc = 0;
    while (argv && argv[argc]) argc++;
    char **out = (char **) calloc(argc + 4, sizeof(char *));
    char *ni = strdup(fi);
    if (!out || !ni) {
        free(out);
        free(ni);
        return 0;
    }
    size_t k = 0;
    out[k++] = ni;
    if (opt) out[k++] = strdup(opt);
    out[k++] = (char *) path;
    for (size_t i = 1; i < argc; i++) out[k++] = argv[i];
    out[k] = NULL;
    *ninterp = ni;
    *nargv = out;
    return 1;
}

static int md3_execve(const char *path, char *const argv[], char *const envp[]) {
    static int (*real)(const char *, char *const[], char *const[]);
    if (!real) real = (int (*)(const char *, char *const[], char *const[])) LOOKUP("execve");
    char b_[MD3_PATH_MAX];
    const char *p = fix(path, b_, sizeof(b_));
    char **env = fix_env(envp);
    char *ni = NULL;
    char **nargv = NULL;
    int rc;
    int saved;
    if (shebang_fix(p, argv, &ni, &nargv)) {
        rc = real(ni, nargv, env);
        saved = errno;
        free(ni);
        free(nargv);
    } else {
        rc = real(p, argv, env);
        saved = errno;
    }
    free_env(env, envp);
    errno = saved;
    return rc;
}

int execve(const char *path, char *const argv[], char *const envp[]) {
    return md3_execve(path, argv, envp);
}

int execv(const char *path, char *const argv[]) {
    return md3_execve(path, argv, environ);
}

static int md3_execvpe(const char *file, char *const argv[], char *const envp[]) {
    if (!file || !*file) {
        errno = ENOENT;
        return -1;
    }
    if (strchr(file, '/')) {
        int rc = md3_execve(file, argv, envp);
        if (errno == ENOEXEC) {
            size_t argc = 0;
            while (argv && argv[argc]) argc++;
            char **na = (char **) calloc(argc + 3, sizeof(char *));
            if (na) {
                na[0] = (char *) "sh";
                na[1] = (char *) file;
                for (size_t i = 1; i < argc; i++) na[i + 1] = argv[i];
                const char *prefix = getenv("PREFIX");
                char sh[MD3_PATH_MAX];
                snprintf(sh, sizeof(sh), "%s/bin/sh", prefix ? prefix : "/system");
                md3_execve(sh, na, envp);
                free(na);
            }
        }
        return rc;
    }
    const char *path = getenv("PATH");
    if (!path) path = "/system/bin:/system/xbin";
    size_t flen = strlen(file);
    int err = ENOENT;
    const char *s = path;
    for (;;) {
        const char *e = strchr(s, ':');
        size_t dl = e ? (size_t) (e - s) : strlen(s);
        char full[MD3_PATH_MAX];
        if (dl + 1 + flen + 1 <= sizeof(full)) {
            if (dl == 0) {
                memcpy(full, file, flen + 1);
            } else {
                memcpy(full, s, dl);
                full[dl] = '/';
                memcpy(full + dl + 1, file, flen + 1);
            }
            md3_execve(full, argv, envp);
            if (errno == EACCES) err = EACCES;
            else if (errno != ENOENT && errno != ENOTDIR && errno != ESTALE && errno != ENODEV && errno != ETIMEDOUT) return -1;
        }
        if (!e) break;
        s = e + 1;
    }
    errno = err;
    return -1;
}

int execvp(const char *file, char *const argv[]) {
    return md3_execvpe(file, argv, environ);
}

int execvpe(const char *file, char *const argv[], char *const envp[]) {
    return md3_execvpe(file, argv, envp);
}

static char **collect_args(const char *arg0, va_list ap, size_t *count) {
    va_list cp;
    va_copy(cp, ap);
    size_t n = 1;
    while (va_arg(cp, char *) != NULL) n++;
    va_end(cp);
    char **v = (char **) calloc(n + 1, sizeof(char *));
    if (!v) return NULL;
    v[0] = (char *) arg0;
    for (size_t i = 1; i < n; i++) v[i] = va_arg(ap, char *);
    v[n] = NULL;
    (void) va_arg(ap, char *);
    *count = n;
    return v;
}

int execl(const char *path, const char *arg0, ...) {
    va_list ap;
    size_t n;
    va_start(ap, arg0);
    char **v = collect_args(arg0, ap, &n);
    va_end(ap);
    if (!v) return -1;
    int rc = md3_execve(path, v, environ);
    free(v);
    return rc;
}

int execlp(const char *file, const char *arg0, ...) {
    va_list ap;
    size_t n;
    va_start(ap, arg0);
    char **v = collect_args(arg0, ap, &n);
    va_end(ap);
    if (!v) return -1;
    int rc = md3_execvpe(file, v, environ);
    free(v);
    return rc;
}

int execle(const char *path, const char *arg0, ...) {
    va_list ap;
    size_t n;
    va_start(ap, arg0);
    char **v = collect_args(arg0, ap, &n);
    char *const *envp = va_arg(ap, char *const *);
    va_end(ap);
    if (!v) return -1;
    int rc = md3_execve(path, v, envp);
    free(v);
    return rc;
}

#ifdef __GLIBC__
typedef int (*spawn_fn)(pid_t *, const char *, const posix_spawn_file_actions_t *, const posix_spawnattr_t *,
                        char *const[], char *const[]);

static int md3_spawn(int search, pid_t *pid, const char *path, const posix_spawn_file_actions_t *fa,
                     const posix_spawnattr_t *attr, char *const argv[], char *const envp[]) {
    static spawn_fn real_spawn;
    static spawn_fn real_spawnp;
    if (!real_spawn) real_spawn = (spawn_fn) LOOKUP("posix_spawn");
    if (!real_spawnp) real_spawnp = (spawn_fn) LOOKUP("posix_spawnp");
    char b_[MD3_PATH_MAX];
    const char *p = fix(path, b_, sizeof(b_));
    char **env = fix_env(envp);
    char *ni = NULL;
    char **nargv = NULL;
    int rc;
    if (strchr(p, '/') && shebang_fix(p, argv, &ni, &nargv)) {
        rc = real_spawn(pid, ni, fa, attr, nargv, env);
        free(ni);
        free(nargv);
    } else if (search) {
        rc = real_spawnp(pid, p, fa, attr, argv, env);
    } else {
        rc = real_spawn(pid, p, fa, attr, argv, env);
    }
    free_env(env, envp);
    return rc;
}

int posix_spawn(pid_t *pid, const char *path, const posix_spawn_file_actions_t *fa, const posix_spawnattr_t *attr,
                char *const argv[], char *const envp[]) {
    return md3_spawn(0, pid, path, fa, attr, argv, envp);
}

int posix_spawnp(pid_t *pid, const char *file, const posix_spawn_file_actions_t *fa, const posix_spawnattr_t *attr,
                 char *const argv[], char *const envp[]) {
    return md3_spawn(1, pid, file, fa, attr, argv, envp);
}

#endif

int system(const char *cmd) {
    static int (*real)(const char *);
    if (!real) real = (int (*)(const char *)) LOOKUP("system");
    if (!cmd) return real(cmd);
    char *r = replace_all(cmd);
    int rc = real(r ? r : cmd);
    free(r);
    return rc;
}

FILE *popen(const char *cmd, const char *mode) {
    static FILE *(*real)(const char *, const char *);
    if (!real) real = (FILE * (*) (const char *, const char *)) LOOKUP("popen");
    char *r = replace_all(cmd);
    FILE *f = real(r ? r : cmd, mode);
    free(r);
    return f;
}
