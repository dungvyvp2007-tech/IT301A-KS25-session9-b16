"""Giải nén chuỗi lệnh di chuyển cho robot xếp hàng trong kho Tiki."""

_VALID_DIRECTIONS = frozenset({"L", "R", "U", "D"})
_ERROR_MESSAGE = "Chuỗi lệnh không hợp lệ"


def _read_positive_int(text, start):
    """Đọc số nguyên dương bắt đầu tại vị trí start; trả về (giá_trị, vị_trí_mới)."""
    idx = start
    length = len(text)
    while idx < length and "0" <= text[idx] <= "9":
        idx += 1
    if idx == start:
        raise ValueError(_ERROR_MESSAGE)
    value = int(text[start:idx])
    if value <= 0:
        raise ValueError(_ERROR_MESSAGE)
    return value, idx


def decode_v1(commands):
    """Chuỗi lệnh đầy đủ sau khi giải nén; k[...] nghĩa là lặp k lần phần trong ngoặc; sai cú pháp báo ValueError("Chuỗi lệnh không hợp lệ").

    Ý tưởng: Đệ quy phân tích từng khối lệnh theo con trỏ chỉ số từ trái sang phải.
    Độ phức tạp: Thời gian O(n + m), không gian phụ O(d + m) với n là độ dài
    chuỗi vào, m là độ dài chuỗi ra, d là độ sâu lồng ngoặc.
    """
    if not isinstance(commands, str):
        raise ValueError(_ERROR_MESSAGE)

    total = len(commands)

    def _parse_block(pos, inside_brackets):
        chunks = []
        idx = pos

        while idx < total:
            ch = commands[idx]
            if ch in _VALID_DIRECTIONS:
                chunks.append(ch)
                idx += 1
            elif "0" <= ch <= "9":
                repeat_count, idx = _read_positive_int(commands, idx)
                if idx >= total or commands[idx] != "[":
                    raise ValueError(_ERROR_MESSAGE)
                idx += 1  # bỏ qua '['
                inner_text, idx = _parse_block(idx, inside_brackets=True)
                if idx >= total or commands[idx] != "]":
                    raise ValueError(_ERROR_MESSAGE)
                idx += 1  # bỏ qua ']'
                chunks.append(inner_text * repeat_count)
            elif ch == "]":
                if not inside_brackets:
                    raise ValueError(_ERROR_MESSAGE)
                return "".join(chunks), idx
            else:
                raise ValueError(_ERROR_MESSAGE)

        if inside_brackets:
            raise ValueError(_ERROR_MESSAGE)
        return "".join(chunks), idx

    result, end_idx = _parse_block(0, inside_brackets=False)
    if end_idx != total:
        raise ValueError(_ERROR_MESSAGE)
    return result


def decode_v2(commands):
    """Cùng kết quả với decode_v1, cài theo giải pháp thứ hai.

    Ý tưởng: Dùng ngăn xếp lặp (stack) trên heap lưu (chuỗi_trước_ngoặc, số_lần_lặp),
    tránh giới hạn tầng đệ quy của call stack khi chuỗi lồng sâu tới 3.000 tầng.
    Độ phức tạp: Thời gian O(n + m), không gian phụ O(d + m).
    """
    if not isinstance(commands, str):
        raise ValueError(_ERROR_MESSAGE)

    stack = []
    current_chunks = []
    pending_repeat = None

    idx = 0
    total = len(commands)

    while idx < total:
        ch = commands[idx]
        if ch in _VALID_DIRECTIONS:
            if pending_repeat is not None:
                raise ValueError(_ERROR_MESSAGE)
            current_chunks.append(ch)
            idx += 1
        elif "0" <= ch <= "9":
            if pending_repeat is not None:
                raise ValueError(_ERROR_MESSAGE)
            pending_repeat, idx = _read_positive_int(commands, idx)
        elif ch == "[":
            if pending_repeat is None:
                raise ValueError(_ERROR_MESSAGE)
            stack.append(("".join(current_chunks), pending_repeat))
            current_chunks = []
            pending_repeat = None
            idx += 1
        elif ch == "]":
            if pending_repeat is not None or not stack:
                raise ValueError(_ERROR_MESSAGE)
            prefix, repeat_count = stack.pop()
            expanded = "".join(current_chunks) * repeat_count
            current_chunks = [prefix, expanded]
            idx += 1
        else:
            raise ValueError(_ERROR_MESSAGE)

    if pending_repeat is not None or stack:
        raise ValueError(_ERROR_MESSAGE)

    return "".join(current_chunks)


def route_message(commands):
    """Thông báo cho bảng điều khiển robot, dùng giải pháp đã chọn.

    Ý tưởng: Dùng decode_v2 (ngăn xếp lặp) để chịu được chuỗi lồng 3.000 tầng;
    nếu lỗi cú pháp thì trả về thông báo từ chối, nếu hợp lệ thì rút gọn tối đa 12 ký tự.
    Độ phức tạp: Thời gian O(n + m), không gian phụ O(d + m).
    """
    try:
        decoded = decode_v2(commands)
    except ValueError:
        return f"Từ chối: {_ERROR_MESSAGE}"

    total_steps = len(decoded)
    preview = f"{decoded[:12]}..." if total_steps > 12 else decoded
    return f"{total_steps} bước: {preview}"


if __name__ == "__main__":
    for cmd in ("3[R]U", "2[L3[R]]D", "10[U]", "R2[]L", "3[R", "2]R", "0[R]", "2[x]"):
        print(f"{cmd!r:12} -> {route_message(cmd)}")
    print("Lồng 3.000 tầng:", route_message("1[" * 3000 + "R" + "]" * 3000))
