from diary_app.backup import backup_file


def test_backup_fixed_name_overwrite(tmp_path):
    src = tmp_path / "账单表.xls"
    src.write_bytes(b"v1")
    dst = backup_file(src)
    assert dst.name == "账单表_备份.xls"          # 固定文件名，不按日期堆积
    assert dst.read_bytes() == b"v1"
    src.write_bytes(b"v2")
    dst = backup_file(src)                        # 第二次写入：覆盖同一份
    assert dst.name == "账单表_备份.xls"
    assert dst.read_bytes() == b"v2"
    assert len(list(tmp_path.glob("*"))) == 2     # 目录里只有源文件 + 1 份备份


def test_backup_leaves_other_files_alone(tmp_path):
    src = tmp_path / "账单表.xls"
    src.write_bytes(b"x")
    old = tmp_path / "账单表_备份_20260921.xls"   # 旧策略的日期式备份不再被触碰/清理
    old.write_bytes(b"old")
    backup_file(src)
    assert old.exists()
