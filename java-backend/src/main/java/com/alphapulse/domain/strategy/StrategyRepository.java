package com.alphapulse.domain.strategy;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public interface StrategyRepository extends JpaRepository<Strategy, Long> {
    
    List<Strategy> findByUserId(Long userId);
    
    List<Strategy> findByUserIdAndName(Long userId, String name);

    Optional<Strategy> findByIdAndUserId(Long id, Long userId);

    boolean existsByIdAndUserId(Long id, Long userId);
}
