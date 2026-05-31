-- AlphaPulse 数据库索引优化脚本
-- 用于优化查询性能，添加缺失的索引

-- ============================================
-- 1. 用户表索引优化
-- ============================================

-- 已存在的索引:
-- - idx_username (username) - 登录查询
-- - idx_email (email) - 邮箱查询

-- 添加创建时间索引（用于按时间排序查询）
CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at);

-- ============================================
-- 2. 账户表索引优化
-- ============================================

-- 已存在的索引:
-- - idx_user_id (user_id) - 外键索引

-- 添加余额索引（用于查询余额范围）
CREATE INDEX IF NOT EXISTS idx_accounts_balance ON accounts(balance);

-- 添加创建时间索引
CREATE INDEX IF NOT EXISTS idx_accounts_created_at ON accounts(created_at);

-- ============================================
-- 3. 策略表索引优化
-- ============================================

-- 已存在的索引:
-- - idx_user_id (user_id) - 外键索引
-- - idx_name (name) - 策略名称查询

-- 添加复合索引（用户ID + 创建时间，用于按用户和时间排序）
CREATE INDEX IF NOT EXISTS idx_strategies_user_created ON strategies(user_id, created_at DESC);

-- 添加创建时间索引
CREATE INDEX IF NOT EXISTS idx_strategies_created_at ON strategies(created_at);

-- ============================================
-- 4. 回测记录表索引（如果存在）
-- ============================================

-- 假设有回测记录表，添加索引
-- CREATE TABLE IF NOT EXISTS backtest_records (
--     id BIGINT AUTO_INCREMENT PRIMARY KEY,
--     user_id BIGINT NOT NULL,
--     strategy_id BIGINT,
--     symbol VARCHAR(20) NOT NULL,
--     start_date DATE NOT NULL,
--     end_date DATE NOT NULL,
--     initial_capital DECIMAL(15, 2) NOT NULL,
--     final_capital DECIMAL(15, 2) NOT NULL,
--     total_return DECIMAL(10, 4) NOT NULL,
--     created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
--     FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
--     FOREIGN KEY (strategy_id) REFERENCES strategies(id) ON DELETE SET NULL,
--     INDEX idx_user_id (user_id),
--     INDEX idx_strategy_id (strategy_id),
--     INDEX idx_symbol (symbol),
--     INDEX idx_created_at (created_at),
--     INDEX idx_user_created (user_id, created_at DESC)
-- ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- 5. 查看索引使用情况（MySQL 8.0+）
-- ============================================

-- 查看表的所有索引
-- SELECT 
--     TABLE_NAME,
--     INDEX_NAME,
--     COLUMN_NAME,
--     SEQ_IN_INDEX,
--     CARDINALITY
-- FROM 
--     INFORMATION_SCHEMA.STATISTICS
-- WHERE 
--     TABLE_SCHEMA = 'alphapulse'
-- ORDER BY 
--     TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX;

-- ============================================
-- 6. 分析慢查询（需要开启慢查询日志）
-- ============================================

-- 开启慢查询日志（在 my.cnf 或 MySQL 配置中）
-- slow_query_log = 1
-- slow_query_log_file = /var/log/mysql/slow-query.log
-- long_query_time = 1  # 记录超过1秒的查询

-- 查看慢查询
-- SELECT * FROM mysql.slow_log ORDER BY start_time DESC LIMIT 10;
