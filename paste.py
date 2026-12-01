                    if file_key_method == "password":
                        crypt_filefolder.encrypt_file_with_password(output_file_path, file_password)
                    elif file_key_method == "AES":
                        # TODO: AESキーファイルを使った暗号化ロジックを実装
                        log_message('warning', f"公開鍵暗号型 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "RSA":
                        # TODO: 公開鍵暗号化ロジックを実装 (ハイブリッド方式推奨)
                        log_message('warning', f"公開鍵暗号型 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "PGP":
                        # TODO: PGP公開鍵暗号化ロジックを実装 (ハイブリッド方式推奨)
                        log_message('warning', f"公開鍵暗号型 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "password_RSA":
                        # TODO: パスワードと公開鍵暗号化ロジックを実装 (ハイブリッド方式推奨)
                        log_message('warning', f"公開鍵暗号型 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "password_PGP":
                        # TODO: パスワードとPGP公開鍵暗号化ロジックを実装 (ハイブリッド方式推奨)
                        log_message('warning', f"公開鍵暗号型 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "AES_RSA":
                        # TODO: 共通鍵と公開鍵暗号化ロジックを実装 (ハイブリッド方式推奨)
                        log_message('warning', f"公開鍵暗号型 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "AES_PGP":
                        # TODO: 共通鍵とPGP公開鍵暗号化ロジックを実装 (ハイブリッド方式推奨)
                        log_message('warning', f"公開鍵暗号型 (ファイル) は未実装のためスキップ: {file}")
                        continue
