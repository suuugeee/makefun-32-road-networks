# 使用内置 C 模块，避免只读沙箱下重复编译纯 Python 标准库
import _heapq
import _json
import posix


class _JsonCtx:
    # 供 _json.make_scanner 读取的最小上下文配置
    strict = False
    object_hook = None
    object_pairs_hook = None
    parse_float = float
    parse_int = int
    parse_constant = int
    memo = {}


_JSON_TRANS = bytes.maketrans(b" \n", b",,")
_JSON_SCAN = _json.make_scanner(_JsonCtx())


def solve(data: bytes) -> bytes:
    # 借助内置 C JSON 扫描器一次解析全部整数，减少字节切分与逐词 int 转换开销
    nums = _JSON_SCAN("[" + data.rstrip().translate(_JSON_TRANS).decode("ascii") + "]", 0)[0]
    t = nums[0]
    p = 1
    out = []

    heappop = _heapq.heappop
    heappush = _heapq.heappush
    # N <= 5000 < 2^13，用低 13 位存节点编号、高位存距离
    mask = 8191
    shift = 13
    # 最长简单路径 < 5000 * 10^6 = 5e9 < 2^33，1 << 40 留足余量
    inf = 1 << 40
    _range = range
    _len = len
    _iter = iter
    _next = next
    _sum = sum

    for _ in _range(t):
        n = nums[p]
        m = nums[p + 1]
        s = nums[p + 2]
        p += 3
        hubs = nums[p : p + s]
        p += s
        end = p + 3 * m

        if m == 0:
            out.append(f"{s} 0\n")
            continue
        if s == n:
            p = end
            out.append(f"{n} 0\n")
            continue

        # 每个节点的邻接表交替存储 [v0, w0, v1, w1, ...]，避免边元组分配
        adj = [[] for _ in _range(n)]
        for u, v, w in zip(nums[p:end:3], nums[p + 1 : end : 3], nums[p + 2 : end : 3]):
            adj[u].extend((v, w))
        p = end

        dist = [inf] * n
        pq = []
        for h in hubs:
            dist[h] = 0
            if adj[h]:
                pq.append(h)
        if _len(pq) > 1:
            pq.sort()

        while pq:
            x = heappop(pq)
            u = x & mask
            d = x >> shift
            if d != dist[u]:
                continue
            it = _iter(adj[u])
            for v in it:
                nd = d + _next(it)
                if nd < dist[v]:
                    dist[v] = nd
                    # 出度为 0 的节点只更新 dist，不入堆
                    if adj[v]:
                        heappush(pq, (nd << shift) | v)

        unreach = dist.count(inf)
        out.append(f"{n - unreach} {_sum(dist) - unreach * inf}\n")

    return "".join(out).encode("ascii")


def main() -> None:
    in_dir = posix.environ.get(b"MAKEFUN_INPUT_DIR", b"/input")
    out_dir = posix.environ.get(b"MAKEFUN_OUTPUT_DIR", b"/output")
    names = posix.listdir(in_dir)
    name = names[0]
    for entry in names:
        if entry.endswith(b".in"):
            name = entry
            break

    fd = posix.open(in_dir + b"/" + name, posix.O_RDONLY)
    try:
        size = posix.fstat(fd).st_size
        data = posix.read(fd, size)
        if len(data) < size:
            chunks = [data]
            while True:
                chunk = posix.read(fd, size)
                if not chunk:
                    break
                chunks.append(chunk)
            data = b"".join(chunks)
    finally:
        posix.close(fd)

    result = solve(data)

    out_name = name[:-3] + b".out" if name.endswith(b".in") else name + b".out"
    ofd = posix.open(
        out_dir + b"/" + out_name,
        posix.O_WRONLY | posix.O_CREAT | posix.O_TRUNC,
        0o644,
    )
    try:
        view = memoryview(result)
        written = 0
        total = len(result)
        while written < total:
            written += posix.write(ofd, view[written:])
    finally:
        posix.close(ofd)


if __name__ == "__main__":
    main()
