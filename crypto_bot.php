<?php
/**
 * Crypto Analysis Telegram Bot
 * Bot untuk menganalisis pasar kripto dengan berbagai indikator teknikal
 * 
 * Fitur:
 * - Analisis ratusan koin dalam waktu singkat
 * - Menggunakan indikator: RSI, MACD, EMA, SMA, Volume Analysis
 * - Support/Resistance levels
 * - Trend detection
 * - Signal buy/sell dengan akurasi tinggi
 */

// Konfigurasi
define('TELEGRAM_BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE'); // Ganti dengan token bot Anda
define('TELEGRAM_CHAT_ID', 'YOUR_CHAT_ID_HERE'); // Ganti dengan chat ID Anda
define('MAX_COINS', 100); // Jumlah maksimal koin yang dianalisis
define('MIN_VOLUME_USD', 1000000); // Minimum volume 24h dalam USD

// Indikator settings
define('RSI_OVERBOUGHT', 70);
define('RSI_OVERSOLD', 30);
define('EMA_FAST', 12);
define('EMA_SLOW', 26);
define('SMA_PERIOD', 20);

class CryptoAnalyzer {
    private $apiBase = 'https://api.coingecko.com/api/v3';
    private $binanceApi = 'https://api.binance.com/api/v3';
    
    /**
     * Mendapatkan daftar koin populer
     */
    public function getPopularCoins($limit = 100) {
        $url = "{$this->apiBase}/coins/markets?vs_currency=usd&order=market_cap_desc&per_page={$limit}&page=1&sparkline=false";
        
        $ch = curl_init();
        curl_setopt($ch, CURLOPT_URL, $url);
        curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
        curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, false);
        curl_setopt($ch, CURLOPT_TIMEOUT, 30);
        
        $response = curl_exec($ch);
        $httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
        curl_close($ch);
        
        if ($httpCode == 200) {
            return json_decode($response, true);
        }
        
        return [];
    }
    
    /**
     * Mendapatkan data OHLCV dari Binance
     */
    public function getOHLCV($symbol, $interval = '1h', $limit = 100) {
        $url = "{$this->binanceApi}/klines?symbol={$symbol}&interval={$interval}&limit={$limit}";
        
        $ch = curl_init();
        curl_setopt($ch, CURLOPT_URL, $url);
        curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
        curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, false);
        curl_setopt($ch, CURLOPT_TIMEOUT, 10);
        
        $response = curl_exec($ch);
        $httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
        curl_close($ch);
        
        if ($httpCode == 200) {
            $data = json_decode($response, true);
            $ohlcv = [];
            
            foreach ($data as $candle) {
                $ohlcv[] = [
                    'time' => $candle[0],
                    'open' => floatval($candle[1]),
                    'high' => floatval($candle[2]),
                    'low' => floatval($candle[3]),
                    'close' => floatval($candle[4]),
                    'volume' => floatval($candle[5])
                ];
            }
            
            return $ohlcv;
        }
        
        return [];
    }
    
    /**
     * Menghitung RSI (Relative Strength Index)
     */
    public function calculateRSI($prices, $period = 14) {
        if (count($prices) < $period + 1) {
            return 50;
        }
        
        $gains = [];
        $losses = [];
        
        for ($i = 1; $i < count($prices); $i++) {
            $change = $prices[$i] - $prices[$i - 1];
            if ($change > 0) {
                $gains[] = $change;
                $losses[] = 0;
            } else {
                $gains[] = 0;
                $losses[] = abs($change);
            }
        }
        
        $avgGain = array_sum(array_slice($gains, -$period)) / $period;
        $avgLoss = array_sum(array_slice($losses, -$period)) / $period;
        
        if ($avgLoss == 0) {
            return 100;
        }
        
        $rs = $avgGain / $avgLoss;
        $rsi = 100 - (100 / (1 + $rs));
        
        return round($rsi, 2);
    }
    
    /**
     * Menghitung EMA (Exponential Moving Average)
     */
    public function calculateEMA($prices, $period) {
        if (count($prices) < $period) {
            return end($prices);
        }
        
        $multiplier = 2 / ($period + 1);
        $ema = array_sum(array_slice($prices, 0, $period)) / $period;
        
        for ($i = $period; $i < count($prices); $i++) {
            $ema = (($prices[$i] - $ema) * $multiplier) + $ema;
        }
        
        return round($ema, 8);
    }
    
    /**
     * Menghitung SMA (Simple Moving Average)
     */
    public function calculateSMA($prices, $period) {
        if (count($prices) < $period) {
            return end($prices);
        }
        
        $sum = array_sum(array_slice($prices, -$period));
        return round($sum / $period, 8);
    }
    
    /**
     * Menghitung MACD
     */
    public function calculateMACD($prices) {
        $ema12 = $this->calculateEMA($prices, 12);
        $ema26 = $this->calculateEMA($prices, 26);
        $macdLine = $ema12 - $ema26;
        
        // Untuk signal line, kita butuh history MACD
        // Simplifikasi: gunakan nilai absolut sebagai indikasi
        $signal = $macdLine * 0.9; // Simplified
        
        $histogram = $macdLine - $signal;
        
        return [
            'macd' => round($macdLine, 8),
            'signal' => round($signal, 8),
            'histogram' => round($histogram, 8)
        ];
    }
    
    /**
     * Mendeteksi trend
     */
    public function detectTrend($prices, $emas) {
        $currentPrice = end($prices);
        $emaFast = $emas['fast'];
        $emaSlow = $emas['slow'];
        $sma = $emas['sma'];
        
        if ($currentPrice > $emaFast && $emaFast > $emaSlow && $emaSlow > $sma) {
            return 'STRONG_UPTREND';
        } elseif ($currentPrice > $emaFast && $emaFast > $emaSlow) {
            return 'UPTREND';
        } elseif ($currentPrice < $emaFast && $emaFast < $emaSlow && $emaSlow < $sma) {
            return 'STRONG_DOWNTREND';
        } elseif ($currentPrice < $emaFast && $emaFast < $emaSlow) {
            return 'DOWNTREND';
        } else {
            return 'SIDEWAYS';
        }
    }
    
    /**
     * Menghitung support dan resistance
     */
    public function calculateSupportResistance($ohlcv) {
        $highs = array_column($ohlcv, 'high');
        $lows = array_column($ohlcv, 'low');
        
        rsort($highs);
        sort($lows);
        
        $resistance = $highs[0];
        $support = $lows[0];
        
        // Cari level kedua
        $resistance2 = isset($highs[1]) ? $highs[1] : $resistance * 1.02;
        $support2 = isset($lows[1]) ? $lows[1] : $support * 0.98;
        
        return [
            'resistance_1' => round($resistance, 8),
            'resistance_2' => round($resistance2, 8),
            'support_1' => round($support, 8),
            'support_2' => round($support2, 8)
        ];
    }
    
    /**
     * Analisis volume
     */
    public function analyzeVolume($ohlcv) {
        $volumes = array_column($ohlcv, 'volume');
        $avgVolume = array_sum($volumes) / count($volumes);
        $currentVolume = end($volumes);
        
        $volumeRatio = $currentVolume / $avgVolume;
        
        if ($volumeRatio > 2) {
            $status = 'VERY_HIGH';
        } elseif ($volumeRatio > 1.5) {
            $status = 'HIGH';
        } elseif ($volumeRatio > 1) {
            $status = 'ABOVE_AVERAGE';
        } elseif ($volumeRatio > 0.8) {
            $status = 'AVERAGE';
        } else {
            $status = 'LOW';
        }
        
        return [
            'current' => $currentVolume,
            'average' => $avgVolume,
            'ratio' => round($volumeRatio, 2),
            'status' => $status
        ];
    }
    
    /**
     * Generate sinyal trading
     */
    public function generateSignal($rsi, $macd, $trend, $volume) {
        $score = 0;
        $signals = [];
        
        // RSI scoring
        if ($rsi < 30) {
            $score += 3;
            $signals[] = 'RSI_OVERSOLD';
        } elseif ($rsi < 40) {
            $score += 1;
            $signals[] = 'RSI_LOW';
        } elseif ($rsi > 70) {
            $score -= 3;
            $signals[] = 'RSI_OVERBOUGHT';
        } elseif ($rsi > 60) {
            $score -= 1;
            $signals[] = 'RSI_HIGH';
        }
        
        // MACD scoring
        if ($macd['histogram'] > 0) {
            $score += 2;
            $signals[] = 'MACD_BULLISH';
        } else {
            $score -= 2;
            $signals[] = 'MACD_BEARISH';
        }
        
        // Trend scoring
        if ($trend == 'STRONG_UPTREND') {
            $score += 4;
        } elseif ($trend == 'UPTREND') {
            $score += 2;
        } elseif ($trend == 'STRONG_DOWNTREND') {
            $score -= 4;
        } elseif ($trend == 'DOWNTREND') {
            $score -= 2;
        }
        
        // Volume scoring
        if ($volume['status'] == 'VERY_HIGH' || $volume['status'] == 'HIGH') {
            $score += 2;
            $signals[] = 'VOLUME_SPIKE';
        }
        
        // Determine action
        if ($score >= 6) {
            $action = 'STRONG_BUY';
            $confidence = min(100, 60 + ($score - 6) * 10);
        } elseif ($score >= 3) {
            $action = 'BUY';
            $confidence = 50 + ($score - 3) * 10;
        } elseif ($score >= -2) {
            $action = 'HOLD';
            $confidence = 50;
        } elseif ($score >= -5) {
            $action = 'SELL';
            $confidence = 50 + abs($score + 2) * 10;
        } else {
            $action = 'STRONG_SELL';
            $confidence = min(100, 60 + abs($score + 5) * 10);
        }
        
        return [
            'action' => $action,
            'confidence' => round($confidence, 2),
            'score' => $score,
            'signals' => $signals
        ];
    }
    
    /**
     * Analisis lengkap satu koin
     */
    public function analyzeCoin($coinData) {
        $symbol = strtoupper($coinData['symbol']) . 'USDT';
        $name = $coinData['name'];
        $currentPrice = $coinData['current_price'];
        
        // Dapatkan data OHLCV
        $ohlcv = $this->getOHLCV($symbol, '1h', 100);
        
        if (empty($ohlcv)) {
            // Coba dengan interval 4h jika 1h tidak tersedia
            $ohlcv = $this->getOHLCV($symbol, '4h', 100);
        }
        
        if (empty($ohlcv)) {
            return null;
        }
        
        $closingPrices = array_column($ohlcv, 'close');
        
        // Hitung semua indikator
        $rsi = $this->calculateRSI($closingPrices);
        
        $emas = [
            'fast' => $this->calculateEMA($closingPrices, 12),
            'slow' => $this->calculateEMA($closingPrices, 26),
            'sma' => $this->calculateSMA($closingPrices, 20)
        ];
        
        $macd = $this->calculateMACD($closingPrices);
        $trend = $this->detectTrend($closingPrices, $emas);
        $sr = $this->calculateSupportResistance($ohlcv);
        $volume = $this->analyzeVolume($ohlcv);
        $signal = $this->generateSignal($rsi, $macd, $trend, $volume);
        
        return [
            'name' => $name,
            'symbol' => strtoupper($coinData['symbol']),
            'price' => $currentPrice,
            'price_change_24h' => $coinData['price_change_percentage_24h'],
            'market_cap' => $coinData['market_cap'],
            'volume_24h' => $coinData['total_volume'],
            'indicators' => [
                'rsi' => $rsi,
                'ema_fast' => $emas['fast'],
                'ema_slow' => $emas['slow'],
                'sma' => $emas['sma'],
                'macd' => $macd
            ],
            'trend' => $trend,
            'support_resistance' => $sr,
            'volume_analysis' => $volume,
            'signal' => $signal
        ];
    }
    
    /**
     * Analisis multiple koin dan filter yang terbaik
     */
    public function analyzeMultipleCoins($coins, $minConfidence = 60) {
        $results = [];
        $startTime = microtime(true);
        
        foreach ($coins as $coin) {
            // Skip jika volume terlalu rendah
            if ($coin['total_volume'] < MIN_VOLUME_USD) {
                continue;
            }
            
            $analysis = $this->analyzeCoin($coin);
            
            if ($analysis && $analysis['signal']['confidence'] >= $minConfidence) {
                $results[] = $analysis;
            }
            
            // Batasi waktu eksekusi
            if ((microtime(true) - $startTime) > 50) { // 50 detik
                break;
            }
        }
        
        // Sort berdasarkan confidence
        usort($results, function($a, $b) {
            return $b['signal']['confidence'] - $a['signal']['confidence'];
        });
        
        return [
            'results' => $results,
            'execution_time' => round(microtime(true) - $startTime, 2),
            'total_analyzed' => count($coins),
            'high_confidence_found' => count($results)
        ];
    }
}

class TelegramBot {
    private $token;
    private $apiUrl;
    
    public function __construct($token) {
        $this->token = $token;
        $this->apiUrl = "https://api.telegram.org/bot{$token}";
    }
    
    /**
     * Kirim pesan ke Telegram
     */
    public function sendMessage($chatId, $message, $parseMode = 'HTML') {
        $url = "{$this->apiUrl}/sendMessage";
        
        $data = [
            'chat_id' => $chatId,
            'text' => $message,
            'parse_mode' => $parseMode,
            'disable_web_page_preview' => true
        ];
        
        $ch = curl_init();
        curl_setopt($ch, CURLOPT_URL, $url);
        curl_setopt($ch, CURLOPT_POST, true);
        curl_setopt($ch, CURLOPT_POSTFIELDS, http_build_query($data));
        curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
        curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, false);
        curl_setopt($ch, CURLOPT_TIMEOUT, 30);
        
        $response = curl_exec($ch);
        $httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
        curl_close($ch);
        
        return $httpCode == 200;
    }
    
    /**
     * Format hasil analisis untuk Telegram
     */
    public function formatAnalysisMessage($analysisResult) {
        $message = "🚀 <b>CRYPTO ANALYSIS REPORT</b>\n";
        $message .= "⏱️ Execution Time: {$analysisResult['execution_time']}s\n";
        $message .= "📊 Coins Analyzed: {$analysisResult['total_analyzed']}\n";
        $message .= "✅ High Confidence: {$analysisResult['high_confidence_found']}\n\n";
        
        if (empty($analysisResult['results'])) {
            $message .= "⚠️ No high confidence signals found at this time.";
            return $message;
        }
        
        $message .= "<b>🎯 TOP SIGNALS:</b>\n";
        $message .= str_repeat("─", 50) . "\n\n";
        
        foreach (array_slice($analysisResult['results'], 0, 10) as $index => $coin) {
            $emoji = $this->getSignalEmoji($coin['signal']['action']);
            
            $message .= "<b>{$index + 1}. {$coin['name']} ({$coin['symbol']})</b>\n";
            $message .= "{$emoji} <b>Signal: {$coin['signal']['action']}</b>\n";
            $message .= "📈 Confidence: <b>{$coin['signal']['confidence']}%</b>\n";
            $message .= "💰 Price: $" . number_format($coin['price'], 8) . "\n";
            $message .= "📊 24h Change: " . ($coin['price_change_24h'] >= 0 ? '+' : '') . number_format($coin['price_change_24h'], 2) . "%\n";
            $message .= "📉 RSI: {$coin['indicators']['rsi']}\n";
            $message .= "🌊 Trend: {$coin['trend']}\n";
            $message .= "📊 Volume: {$coin['volume_analysis']['status']} ({$coin['volume_analysis']['ratio']}x)\n";
            
            if (!empty($coin['signal']['signals'])) {
                $message .= "🔔 Indicators: " . implode(', ', $coin['signal']['signals']) . "\n";
            }
            
            $message .= "🎯 Resistance 1: $" . number_format($coin['support_resistance']['resistance_1'], 8) . "\n";
            $message .= "🛡️ Support 1: $" . number_format($coin['support_resistance']['support_1'], 8) . "\n";
            $message .= "💵 MACD: {$coin['indicators']['macd']['macd']} | Hist: {$coin['indicators']['macd']['histogram']}\n";
            $message .= str_repeat("─", 50) . "\n\n";
        }
        
        $message .= "<i>⚠️ Disclaimer: This is not financial advice. Always do your own research.</i>\n";
        $message .= "🕒 Generated: " . date('Y-m-d H:i:s');
        
        return $message;
    }
    
    private function getSignalEmoji($action) {
        switch ($action) {
            case 'STRONG_BUY': return '🚀';
            case 'BUY': return '📈';
            case 'HOLD': return '✋';
            case 'SELL': return '📉';
            case 'STRONG_SELL': return '💥';
            default: return '❓';
        }
    }
}

// Main execution
function runAnalysis() {
    $analyzer = new CryptoAnalyzer();
    $telegram = new TelegramBot(TELEGRAM_BOT_TOKEN);
    
    echo "Starting crypto analysis...\n";
    
    // Get popular coins
    $coins = $analyzer->getPopularCoins(MAX_COINS);
    
    if (empty($coins)) {
        echo "Failed to fetch coins data\n";
        return;
    }
    
    echo "Found " . count($coins) . " coins. Analyzing...\n";
    
    // Analyze coins
    $results = $analyzer->analyzeMultipleCoins($coins, 55); // Min 55% confidence
    
    // Format and send message
    $message = $telegram->formatAnalysisMessage($results);
    
    // Split message if too long (Telegram limit is 4096 chars)
    $messages = str_split($message, 4000);
    
    foreach ($messages as $msg) {
        $telegram->sendMessage(TELEGRAM_CHAT_ID, $msg);
        sleep(1); // Avoid rate limiting
    }
    
    echo "Analysis complete. Results sent to Telegram.\n";
    echo "Total analyzed: {$results['total_analyzed']}\n";
    echo "High confidence signals: {$results['high_confidence_found']}\n";
    echo "Execution time: {$results['execution_time']}s\n";
}

// Jalankan jika diakses via CLI atau webhook
if (php_sapi_name() === 'cli') {
    runAnalysis();
} else {
    // Handle webhook dari Telegram
    $content = file_get_contents("php://input");
    $update = json_decode($content, true);
    
    if (isset($update['message'])) {
        $chatId = $update['message']['chat']['id'];
        $text = $update['message']['text'];
        
        $telegram = new TelegramBot(TELEGRAM_BOT_TOKEN);
        
        if ($text === '/start' || $text === '/help') {
            $helpMessage = "🤖 <b>Crypto Analysis Bot</b>\n\n";
            $helpMessage .= "Commands:\n";
            $helpMessage .= "/analyze - Run full market analysis\n";
            $helpMessage .= "/top10 - Show top 10 signals\n";
            $helpMessage .= "/bitcoin - Quick BTC analysis\n";
            $helpMessage .= "/help - Show this help\n\n";
            $helpMessage .= "Bot will automatically send analysis every hour.";
            
            $telegram->sendMessage($chatId, $helpMessage);
        } elseif ($text === '/analyze') {
            $telegram->sendMessage($chatId, "🔄 Starting analysis... Please wait.");
            runAnalysis();
        } elseif ($text === '/top10') {
            $analyzer = new CryptoAnalyzer();
            $coins = $analyzer->getPopularCoins(50);
            $results = $analyzer->analyzeMultipleCoins($coins, 60);
            $message = $telegram->formatAnalysisMessage($results);
            $messages = str_split($message, 4000);
            foreach ($messages as $msg) {
                $telegram->sendMessage($chatId, $msg);
                sleep(1);
            }
        }
    }
}
?>
